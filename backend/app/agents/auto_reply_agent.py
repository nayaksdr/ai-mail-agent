import os
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path

# ✅ Explicit path so .env is found regardless of where uvicorn is launched from
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ✅ Guard: raise early with a clear message if API key is missing
if not OPENAI_API_KEY:
    raise ValueError("[AIService] OPENAI_API_KEY is not set in .env")

client = OpenAI(api_key=OPENAI_API_KEY)


def auto_reply(message: str, sender_name: str = "") -> str:
    """
    Generate a professional AI reply to an incoming email.

    Args:
        message:     The body of the incoming email.
        sender_name: The sender's name (used to personalise the reply).
    """

    # ✅ Personalise greeting if sender name is available
    greeting = f"The email was sent by {sender_name}." if sender_name else ""

    prompt = f"""
    You are a professional email assistant.
    {greeting}
    Reply professionally to the following email:

    {message}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    return response.choices[0].message.content


def generate_followup_body(
    recipient_name: str,
    original_subject: str,
    followup_number: int,
) -> str:
    """
    Generate a follow-up email body for a recipient who hasn't replied.

    Args:
        recipient_name:   Name of the recipient.
        original_subject: Subject line of the original email.
        followup_number:  Which follow-up this is (1, 2, 3 …).
    """
    prompt = f"""
    You are a professional email assistant writing a follow-up email.
    This is follow-up number {followup_number} to {recipient_name},
    who has not yet replied to the original email with subject: "{original_subject}".

    Write a short, polite, and professional follow-up email body.
    - Do NOT repeat the original email in full.
    - Keep it brief (3–5 sentences).
    - End with a clear and friendly call to action.
    - Do not include a subject line, just the body.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content