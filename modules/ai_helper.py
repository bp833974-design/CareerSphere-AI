
import os
import json
import wave
import tempfile
import pyttsx3

from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from vosk import Model, KaldiRecognizer
from faster_whisper import WhisperModel

# Load environment variables
load_dotenv()

# Vosk model location
BASE_DIR = Path(__file__).resolve().parent.parent
VOSK_MODEL_PATH = BASE_DIR / "models" / "vosk-model-en-us-0.22-lgraph"
WHISPER_MODEL = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

def get_client():
    """Create and return the Groq API client."""
    key = os.getenv("GROQ_API_KEY")

    if not key:
        raise ValueError(
            "GROQ_API_KEY is missing. Add it to your .env file."
        )

    return Groq(api_key=key)


def ask_ai(prompt, model="openai/gpt-oss-20b"):
    """Generate AI responses using Groq."""
    client = get_client()

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_completion_tokens=4000
    )

    return response.choices[0].message.content


def text_to_speech(text):
    """Convert text into speech locally using pyttsx3."""

    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    engine.setProperty("volume", 1.0)

    with tempfile.NamedTemporaryFile(
        suffix=".wav", delete=False
    ) as audio:
        audio_path = audio.name

    try:
        engine.save_to_file(text, audio_path)
        engine.runAndWait()

        with open(audio_path, "rb") as audio:
            return audio.read()

    finally:
        engine.stop()
        if os.path.exists(audio_path):
            os.remove(audio_path)


def speech_to_text(audio_file):
    """Convert recorded audio into text locally using Faster Whisper."""

    audio_file.seek(0)

    segments, info = WHISPER_MODEL.transcribe(
    audio_file,
    beam_size=1,
    vad_filter=True,
    initial_prompt="Machine learning, artificial intelligence, bias, variance, underfitting, overfitting, cross-validation, regularization, model complexity, gradient descent, neural networks, training data, testing data."
)

    transcript = " ".join(
        segment.text.strip() for segment in segments
    ).strip()

    if not transcript:
        raise ValueError("No speech detected. Please record again.")

    return transcript
