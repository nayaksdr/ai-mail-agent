import os
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path

# ✅ Consistent with all other service files
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ✅ Guard: fail immediately with a clear message if key is missing
if not OPENAI_API_KEY:
    raise ValueError("[AIService] OPENAI_API_KEY is not set in .env")

client = OpenAI(api_key=OPENAI_API_KEY)


def auto_reply(message: str, sender_name: str = "") -> str:
    """
    Generate a professional, context-aware email reply using GPT-4o-mini.
    """
    greeting = f"The sender's name is {sender_name}. " if sender_name else ""

    prompt = f"""You are a professional email assistant.
{greeting}Write a concise, friendly, and professional reply to the following email.
Keep it under 150 words. Do not use placeholder brackets — write a complete reply.

Email:
\"\"\"
{message}
\"\"\"
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300,
        temperature=0.7,
    )

    return response.choices[0].message.content.strip()


def generate_followup_body(
    recipient_name: str, original_subject: str, followup_number: int
) -> str:
    """
    Generate a personalised follow-up email body using GPT.
    """
    prompt = f"""Write a short, polite follow-up email (follow-up #{followup_number}).
Recipient name: {recipient_name}
Original email subject: {original_subject}

Keep it under 100 words. Be friendly but not pushy.
Do not include a subject line — only the body.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=200,
        temperature=0.7,
    )

    return response.choices[0].message.content.strip()