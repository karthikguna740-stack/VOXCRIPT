
from audio_processor import prepare_recording
from transcription import transcribe_chunks

from pathlib import Path
import tempfile

AUDIO_FOLDER = Path(
    r"E:\Brandmonk\Internship\Audio_Samples"
)

SUPPORTED = {
    ".mp3", ".wav", ".m4a",
    ".mp4", ".ogg", ".flac"
}

audio_files = [
    f for f in AUDIO_FOLDER.iterdir()
    if f.is_file() and f.suffix.lower() in SUPPORTED
]

if not audio_files:
    print("No supported audio files found!")
    raise SystemExit

print(f"Found {len(audio_files)} recordings.")

for audio_file in audio_files:

    print("\n" + "=" * 50)
    print("Processing:", audio_file.name)

    try:
        with tempfile.TemporaryDirectory() as temp:

            result = prepare_recording(
                audio_file,
                Path(temp)
            )

            print("Duration:", result["duration"])
            print("Transcribing...")

            transcription = transcribe_chunks(
                result["chunks"]
            )

            print("Language:", transcription["language"])
            print("\nTranscript:")
            print(transcription["transcript"])

    except Exception as e:
        print("FAILED:", audio_file.name)
        print("Reason:", str(e))

print("\nBatch test completed.")
