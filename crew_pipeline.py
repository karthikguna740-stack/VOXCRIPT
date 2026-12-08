
import json
import os
import re

from dotenv import load_dotenv
from crewai import Agent, Crew, LLM, Process, Task

from rag_tool import agentic_rag_lookup

load_dotenv(override=True)


def build_llm() -> LLM:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    model_name = os.getenv(
        "GROQ_CHAT_MODEL",
        "openai/gpt-oss-120b"
    ).strip()

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing in your .env file.")

    if not model_name.startswith("groq/"):
        model_name = f"groq/{model_name}"

    return LLM(
        model=model_name,
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1",
        temperature=0.2,
    )


def extract_json(raw_output: str) -> dict:
    """Extract a JSON object from the model output."""
    cleaned = raw_output.strip()

    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try extracting the first complete-looking JSON object.
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start != -1 and end > start:
            return json.loads(cleaned[start:end + 1])

        raise ValueError(
            "CrewAI did not return valid JSON. "
            "Please check the model output and try again."
        )


def run_recording_crew(recording_data: dict) -> dict:
    """Generate original-language and English reports for one recording."""

    llm = build_llm()

    transcript = recording_data.get(
        "transcript",
        recording_data.get("text", "")
    )

    filename = recording_data.get(
        "source_filename",
        recording_data.get("original_filename", "recording")
    )

    detected_language = recording_data.get(
        "detected_language",
        recording_data.get("language", "Unknown")
    )

    if not isinstance(transcript, str) or not transcript.strip():
        raise ValueError("No transcript was provided to CrewAI.")

    recording_data = {
        **recording_data,
        "source_filename": filename,
        "original_filename": filename,
        "transcript": transcript,
        "detected_language": detected_language,
    }

    input_json = json.dumps(
        recording_data,
        ensure_ascii=False,
        indent=2
    )

    coder = Agent(
        role="Multilingual Report Structuring Coder",
        goal=(
            "Create a complete structured report in the original spoken "
            "language and a separate, accurate English translation."
        ),
        backstory=(
            "You are an expert multilingual reporting engineer. "
            "You preserve the original transcript and create a separate "
            "English translation. Never replace the original transcript "
            "with translated text. Use Agentic RAG when domain terminology "
            "or reporting conventions need verification."
        ),
        llm=llm,
        tools=[agentic_rag_lookup],
        verbose=False,
    )

    reviewer = Agent(
        role="Multilingual Quality and Translation Reviewer",
        goal=(
            "Review both the original-language report and its English "
            "translation for accuracy, completeness and consistency."
        ),
        backstory=(
            "You are a strict multilingual reviewer. You preserve the "
            "original language, check the English translation against "
            "the original meaning, and remove unsupported information."
        ),
        llm=llm,
        tools=[agentic_rag_lookup],
        verbose=False,
    )

    tester = Agent(
        role="Report Evaluator and Tester",
        goal=(
            "Validate the original-language report and English translation "
            "and return one complete valid JSON object."
        ),
        backstory=(
            "You are a demanding quality evaluator. You verify that both "
            "language versions are present, complete and consistent. "
            "Return valid JSON only."
        ),
        llm=llm,
        verbose=False,
    )

    code_task = Task(
        description=(
            f"Process the following audio transcription:\n\n{input_json}\n\n"

            "IMPORTANT: Generate TWO separate language versions.\n\n"

            "PART 1 - ORIGINAL LANGUAGE REPORT:\n"
            "1. Keep cleaned_transcript in the original spoken language.\n"
            "2. Write summary in the original spoken language.\n"
            "3. Write key_points in the original spoken language.\n"
            "4. Write action_items in the original spoken language.\n"
            "5. Write topics in the original spoken language.\n"
            "6. Do not translate or replace the original transcript.\n\n"

            "PART 2 - ENGLISH TRANSLATION:\n"
            "Translate the content into clear, natural English.\n"
            "Create an object named english_translation containing:\n"
            "- cleaned_transcript: complete English translation of the transcript.\n"
            "- summary: English summary.\n"
            "- key_points: list of key points in English.\n"
            "- action_items: list of action items in English.\n"
            "- topics: list of topics in English.\n\n"

            "IMPORTANT RULES:\n"
            "1. Do not omit the english_translation object.\n"
            "2. Translate the meaning accurately; do not invent information.\n"
            "3. Preserve names, numbers, dates and technical terms accurately.\n"
            "4. Do not put English translation inside the original-language fields.\n"
            "5. Use Agentic RAG if domain terms need checking.\n\n"

            "Return ONLY valid JSON with this structure:\n"
            "{\n"
            '  "source_filename": "filename",\n'
            '  "detected_language": "detected language",\n'
            '  "cleaned_transcript": "original-language transcript",\n'
            '  "summary": "original-language summary",\n'
            '  "key_points": [],\n'
            '  "action_items": [],\n'
            '  "topics": [],\n'
            '  "english_translation": {\n'
            '    "cleaned_transcript": "complete English translation",\n'
            '    "summary": "English summary",\n'
            '    "key_points": [],\n'
            '    "action_items": [],\n'
            '    "topics": []\n'
            "  }\n"
            "}"
        ),
        expected_output=(
            "One valid JSON object containing the complete original-language "
            "report and the complete English translation in english_translation."
        ),
        agent=coder,
    )

    review_task = Task(
        description=(
            "Review the Coder's complete JSON output.\n"
            "Check the original-language fields against the supplied "
            "original transcript.\n"
            "Check english_translation against the original-language content.\n"
            "Correct translation errors without changing the intended meaning.\n"
            "Do not remove or omit any english_translation fields.\n"
            "Do not invent facts.\n"
            "Return the complete improved JSON object only."
        ),
        expected_output=(
            "Complete reviewed JSON containing both the original-language "
            "report and english_translation."
        ),
        agent=reviewer,
        context=[code_task],
    )

    test_task = Task(
        description=(
            "Evaluate the reviewed JSON.\n"
            "Verify that all original-language fields are present.\n"
            "Verify that english_translation exists and contains "
            "cleaned_transcript, summary, key_points, action_items and topics.\n"
            "Check that the English translation preserves the meaning "
            "of the original-language content.\n"
            "Do not remove either language version.\n"
            "Add an evaluation object with passed (boolean), score (0-100), "
            "and notes (in English).\n"
            "Return the entire final JSON object only, without markdown fences."
        ),
        expected_output=(
            "Complete valid JSON object containing original-language report, "
            "english_translation and evaluation."
        ),
        agent=tester,
        context=[review_task],
    )

    crew = Crew(
        agents=[coder, reviewer, tester],
        tasks=[code_task, review_task, test_task],
        process=Process.sequential,
        verbose=False,
    )

    raw_output = str(crew.kickoff()).strip()
    parsed = extract_json(raw_output)

    # Preserve essential original recording information.
    parsed.setdefault("source_filename", filename)
    parsed.setdefault("detected_language", detected_language)
    parsed.setdefault("cleaned_transcript", transcript)

    # Never silently create an empty or fake English translation.
    english = parsed.get("english_translation")

    if not isinstance(english, dict):
        raise ValueError(
            "English translation is missing from CrewAI output. "
            "The model did not return the required english_translation object."
        )

    required_english_fields = [
        "cleaned_transcript",
        "summary",
        "key_points",
        "action_items",
        "topics",
    ]

    missing_fields = [
        field for field in required_english_fields
        if field not in english
    ]

    if missing_fields:
        raise ValueError(
            "English translation is incomplete. Missing fields: "
            + ", ".join(missing_fields)
        )

    parsed["english_translation"] = english

    parsed.setdefault(
        "evaluation",
        {
            "passed": True,
            "score": "N/A",
            "notes": "No evaluator notes were returned."
        }
    )

    return parsed
