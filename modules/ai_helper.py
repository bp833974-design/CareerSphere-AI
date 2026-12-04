import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def get_client():
    key = os.getenv("GROQ_API_KEY")

    if not key:
        raise ValueError("GROQ_API_KEY is missing. Check your .env file.")

    return Groq(api_key=key)


def ask_ai(prompt, model="openai/gpt-oss-20b"):
    client = get_client()

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.7
    )

    return response.choices[0].message.content


def speech_to_text(audio_file):
    client = get_client()

    audio_file.seek(0)

    result = client.audio.transcriptions.create(
        model="whisper-large-v3",
        file=audio_file
    )

    return result.text
def text_to_speech(text):
    import pyttsx3

    engine = pyttsx3.init()
    engine.setProperty("rate", 170)
    engine.say(text)
    engine.runAndWait()