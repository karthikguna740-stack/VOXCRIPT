
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

WHISPER_MODEL = os.getenv(
    "WHISPER_MODEL",
    "whisper-large-v3-turbo"
)


def transcribe_chunks(chunks, manual_language="Auto"):

    all_segments = []
    detected_language = None

    for index, chunk_path in enumerate(chunks):

        language = None

        if manual_language != "Auto":
            language = manual_language
        elif detected_language:
            language = detected_language

        with open(chunk_path, "rb") as audio_file:

            options = {
                "file": audio_file,
                "model": WHISPER_MODEL,
                "response_format": "verbose_json",
                "timestamp_granularities": ["segment"],
                "temperature": 0
            }

            if language:
                options["language"] = language

            result = client.audio.transcriptions.create(
                **options
            )

        if not detected_language:
            detected_language = getattr(
                result, "language", "Unknown"
            )

        offset = index * 420

        for segment in result.segments:

            start = float(segment.start) + offset
            end = float(segment.end) + offset

            all_segments.append({
                "start": round(start, 2),
                "end": round(end, 2),
                "text": segment.text.strip(),
                "speaker": None
            })

    transcript = " ".join(
        segment["text"] for segment in all_segments
    )

    return {
        "language": detected_language,
        "segments": all_segments,
        "transcript": transcript,
        "confidence": None,
        "quality_notes": [
            "Language confidence is not provided by the transcription API.",
            "Review names, numbers and overlapping speech manually."
        ]
    }
