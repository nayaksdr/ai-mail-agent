import os
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path

# ✅ Explicit path so .env is found regardless of where uvicorn is launched from
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ✅ Guard: raise early with a clear message if API key is missing
if not OPENAI_API_KEY:
    raise ValueError("[EmailGenerator] OPENAI_API_KEY is not set in .env")

client = OpenAI(api_key=OPENAI_API_KEY)


def generate_email(name: str, context: str = "") -> str:
    """
    Generate a professional outbound email for a given recipient.

    Args:
        name:    Recipient's name.
        context: Optional extra context to personalise the email further.
    """

    extra = f"\nAdditional context: {context}" if context else ""

    prompt = f"""
    Write a professional email to {name}
    introducing our AI automation platform.{extra}
    Keep it concise, friendly, and end with a clear call to action.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content