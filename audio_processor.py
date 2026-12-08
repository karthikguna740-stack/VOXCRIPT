
import os
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv(override=True)

SUPPORTED_EXTENSIONS = [
    "mp3", "wav", "m4a", "mp4", "ogg", "flac"
]

CHUNK_SECONDS = 420
DEFAULT_MODEL = "whisper-large-v3-turbo"

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY missing in .env file")

client = Groq(api_key=GROQ_API_KEY)


# ==================================================
# FFMPEG CHECK
# ==================================================

def check_ffmpeg():

    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is not installed or not in PATH.")

    if not shutil.which("ffprobe"):
        raise RuntimeError("FFprobe is not installed or not in PATH.")


# ==================================================
# AUDIO DURATION
# ==================================================

def get_duration(file_path):

    check_ffmpeg()

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        str(file_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )

    data = json.loads(result.stdout)

    return float(data["format"]["duration"])


# ==================================================
# AUDIO NORMALIZATION
# ==================================================

def normalize_audio(input_path, output_path):

    check_ffmpeg()

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "ffmpeg",
        "-y",
        "-i", str(input_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(output_path)
    ]

    subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )

    return output_path


# ==================================================
# SPLIT AUDIO
# ==================================================

def split_audio(audio_path, output_folder):

    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    for old_chunk in output_folder.glob("chunk_*.wav"):
        old_chunk.unlink()

    output_pattern = output_folder / "chunk_%03d.wav"

    command = [
        "ffmpeg",
        "-y",
        "-i", str(audio_path),
        "-f", "segment",
        "-segment_time", str(CHUNK_SECONDS),
        "-reset_timestamps", "1",
        "-c:a", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(output_pattern)
    ]

    subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )

    chunks = sorted(output_folder.glob("chunk_*.wav"))

    if not chunks:
        raise RuntimeError("No audio chunks were generated.")

    return chunks


# ==================================================
# PREPARE RECORDING
# ==================================================

def prepare_recording(input_path, work_folder):

    input_path = Path(input_path)
    work_folder = Path(work_folder)

    if not input_path.exists():
        raise FileNotFoundError(input_path)

    work_folder.mkdir(parents=True, exist_ok=True)

    duration = get_duration(input_path)

    normalized_path = work_folder / "normalized.wav"

    normalize_audio(input_path, normalized_path)

    chunks = split_audio(
        normalized_path,
        work_folder / "chunks"
    )

    return {
        "duration": duration,
        "normalized_audio": str(normalized_path),
        "chunks": [str(chunk) for chunk in chunks]
    }


# ==================================================
# SINGLE CHUNK TRANSCRIPTION
# ==================================================

def transcribe_recording(
    file_bytes=None,
    language=None,
    audio_path=None,
    original_filename=None,
    whisper_model=None,
    **kwargs
):

    if file_bytes is not None:

        if hasattr(file_bytes, "read"):
            file_bytes = file_bytes.read()

        audio_data = file_bytes

    elif audio_path is not None:

        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(audio_path)

        audio_data = audio_path.read_bytes()

    else:
        raise ValueError("No audio file provided.")

    filename = original_filename or (
        Path(audio_path).name if audio_path else "recording.wav"
    )

    model = whisper_model or DEFAULT_MODEL

    args = {
        "file": (filename, audio_data),
        "model": model,
        "response_format": "verbose_json"
    }

    if language and language.lower() not in ("auto", "automatic"):
        args["language"] = language

    response = client.audio.transcriptions.create(**args)

    detected_language = getattr(
        response, "language", "Unknown"
    )

    return {
        "text": response.text,
        "language": detected_language,
        "detected_language": detected_language,
        "filename": filename
    }


# ==================================================
# COMPLETE UPLOADED RECORDING
# ==================================================

def transcribe_uploaded_recording(
    file_bytes,
    original_filename,
    whisper_model=None
):

    if not file_bytes:
        raise ValueError("Uploaded audio file is empty.")

    extension = Path(original_filename).suffix.lower()

    if extension.lstrip(".") not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported audio format: {extension}")

    with tempfile.TemporaryDirectory() as temp_dir:

        work_folder = Path(temp_dir)

        original_path = work_folder / f"original{extension}"

        original_path.write_bytes(file_bytes)

        # Normalize and split
        recording = prepare_recording(
            original_path,
            work_folder / "processed"
        )

        transcripts = []
        detected_language = "Unknown"

        chunks = recording["chunks"]

        for index, chunk in enumerate(chunks):

            print(
                f"Transcribing chunk {index + 1}/{len(chunks)}..."
            )

            result = transcribe_recording(
                audio_path=chunk,
                original_filename=f"chunk_{index + 1}.wav",
                whisper_model=whisper_model
            )

            transcripts.append(result["text"])

            if result["language"] != "Unknown":
                detected_language = result["language"]

        complete_text = "\n".join(transcripts)

        if not complete_text.strip():
            raise RuntimeError("Whisper returned an empty transcript.")

        return {
            "text": complete_text,
            "transcript": complete_text,
            "language": detected_language,
            "detected_language": detected_language,
            "original_filename": original_filename,
            "duration": recording["duration"],
            "total_chunks": len(chunks)
        }


# ==================================================
# TRANSCRIBE ALL PREPARED CHUNKS
# ==================================================

def transcribe_chunks(chunks, original_filename=None, whisper_model=None):

    transcripts = []
    detected_language = "Unknown"

    for index, chunk in enumerate(chunks):

        result = transcribe_recording(
            audio_path=chunk,
            original_filename=original_filename or f"chunk_{index + 1}.wav",
            whisper_model=whisper_model
        )

        transcripts.append(result["text"])

        if result["language"] != "Unknown":
            detected_language = result["language"]

    return {
        "text": "\n".join(transcripts),
        "language": detected_language,
        "detected_language": detected_language
    }
