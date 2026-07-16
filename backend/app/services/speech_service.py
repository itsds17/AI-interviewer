import io
import tempfile
import os
from pathlib import Path
import openai
from app.core.config import settings

# Supported audio formats by Whisper
SUPPORTED_FORMATS = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm", ".ogg"}


async def transcribe_audio(audio_bytes: bytes, filename: str = "audio.webm") -> dict:
    """
    Transcribe audio using OpenAI Whisper API.

    Returns:
    {
        "text": "transcribed text",
        "language": "en",
        "duration": 45.2
    }
    """
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not configured")

    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_FORMATS:
        ext = ".webm"  # default fallback

    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    # Write to temp file (Whisper requires file-like object with name)
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        with open(tmp_path, "rb") as audio_file:
            response = await client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json",
                language="en",  # set to None for auto-detect
            )

        return {
            "text": response.text,
            "language": getattr(response, "language", "en"),
            "duration": getattr(response, "duration", None),
        }
    finally:
        os.unlink(tmp_path)


def clean_transcript(text: str) -> str:
    """Clean and normalize transcript text."""
    if not text:
        return ""
    # Remove filler words for cleaner evaluation
    # (keep original for display, use cleaned for scoring)
    text = text.strip()
    # Capitalize first letter
    if text:
        text = text[0].upper() + text[1:]
    return text


async def save_audio(audio_bytes: bytes, filename: str, upload_dir: str = "uploads/audio") -> str:
    """Save audio file and return relative path."""
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, filename)
    with open(file_path, "wb") as f:
        f.write(audio_bytes)
    return file_path
