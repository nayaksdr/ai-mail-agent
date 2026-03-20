# backend/app/services/email_sender.py
import smtplib
import uuid
import os
import base64
import html as _html
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

from app.oauth_helper import get_access_token  # noqa: E402

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")
SENDER_NAME = os.getenv("SENDER_NAME", "AI Mail Agent")
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
# ⚠️  Set BASE_URL in your .env to your public URL (ngrok/domain) — 
#     localhost is unreachable from Gmail/Outlook so opens will never be tracked.
#     Example: BASE_URL=https://abc123.ngrok.io


def send_email(
    to_email: str,
    to_name: str,
    subject: str,
    body: str,
    tracking_id: str = None,
    reply_to_message_id: str = None,
) -> dict:
    if not SMTP_USER:
        raise ValueError("[EmailSender] SMTP_USER is not set in .env — cannot send email.")

    if not tracking_id:
        tracking_id = str(uuid.uuid4())

    message_id = f"<{tracking_id}@aimail.agent>"

    msg = MIMEMultipart("alternative")

    subject = _replace_placeholders(subject, to_name, to_email)
    body = _replace_placeholders(body, to_name, to_email)

    msg["Subject"] = subject
    msg["From"] = formataddr((SENDER_NAME, SMTP_USER))
    msg["To"] = formataddr((to_name, to_email))
    msg["Message-ID"] = message_id
    msg["Reply-To"] = SMTP_USER

    # ✅ FIX: set threading headers so replies carry the tracking_id back
    if reply_to_message_id:
        msg["In-Reply-To"] = reply_to_message_id
        msg["References"] = reply_to_message_id

    msg.attach(MIMEText(body, "plain"))

    safe_body = _html.escape(body).replace("\n", "<br>")
    tracking_pixel = (
        f'<img src="{BASE_URL.rstrip("/")}/track/open/{tracking_id}" '
        f'width="1" height="1" style="opacity:0;" alt="" />'
    )
    html_body = f"""
    <html>
      <body style="font-family:Arial,sans-serif;font-size:14px;color:#333;">
        {safe_body}
        {tracking_pixel}
      </body>
    </html>
    """
    msg.attach(MIMEText(html_body, "html"))

    try:
        access_token = get_access_token()
    except RuntimeError as e:
        raise RuntimeError(
            "[EmailSender] Failed to obtain access token. "
            "Open http://localhost:8000/auth/login and re-authorise, then retry."
        ) from e

    if not access_token:
        raise RuntimeError(
            "[EmailSender] No access token available. "
            "Open http://localhost:8000/auth/login and authorise the account."
        )

    auth_string = f"user={SMTP_USER}\x01auth=Bearer {access_token}\x01\x01"
    xoauth2_token = base64.b64encode(auth_string.encode()).decode()

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()

            code, response = server.docmd("AUTH", f"XOAUTH2 {xoauth2_token}")

            if code != 235:
                raise smtplib.SMTPAuthenticationError(
                    code,
                    (
                        f"XOAUTH2 failed ({code}): {response!r}. "
                        "Re-authorise at http://localhost:8000/auth/login"
                    ),
                )

            server.sendmail(SMTP_USER, [to_email], msg.as_string())

    except smtplib.SMTPAuthenticationError as auth_err:
        raise RuntimeError(
            "[EmailSender] SMTP authentication failed. "
            "Open http://localhost:8000/auth/login to re-authorise.\n"
            f"Underlying error: {auth_err}"
        ) from auth_err
    except Exception as e:
        raise RuntimeError(f"[EmailSender] Failed to send email: {e}") from e

    return {"tracking_id": tracking_id, "message_id": message_id}


def _replace_placeholders(text: str, to_name: str, to_email: str) -> str:
    if text is None:
        return text
    first_name = to_name.split()[0] if to_name else ""
    replacements = {
        "{name}": to_name,
        "{first_name}": first_name,
        "{email}": to_email,
        "{Name}": to_name,
        "{First_Name}": first_name,
    }
    for placeholder, value in replacements.items():
        text = text.replace(placeholder, value or "")
    return text