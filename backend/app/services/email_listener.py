import imaplib
import email
import re
import os
import requests
from email.header import decode_header
from datetime import datetime
from dotenv import load_dotenv
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

IMAP_HOST = os.getenv("IMAP_HOST", "imap.gmail.com")
EMAIL_USER = os.getenv("SMTP_USER")
SCOPES = ['https://mail.google.com/']


def _decode_header_value(value: str) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    decoded = []
    for part, enc in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(enc or "utf-8", errors="ignore"))
        else:
            decoded.append(part)
    return " ".join(decoded)


def _extract_body(msg) -> str:
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    body = payload.decode("utf-8", errors="ignore")
                    break
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            body = payload.decode("utf-8", errors="ignore")
    return body.strip()


def _extract_email_address(raw: str) -> str:
    match = re.search(r"<(.+?)>", raw)
    return match.group(1) if match else raw.strip()


def _parse_tracking_id_from_references(references: str):
    if not references:
        return None
    match = re.search(r"<([a-f0-9\-]{36})@aimail\.agent>", references)
    return match.group(1) if match else None


def get_access_token():
    """Refresh OAuth2 access token using stored refresh token."""
    data = {
        "client_id": os.getenv("GOOGLE_CLIENT_ID"),
        "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
        "refresh_token": os.getenv("GOOGLE_REFRESH_TOKEN"),
        "grant_type": "refresh_token",
    }
    response = requests.post("https://oauth2.googleapis.com/token", data=data)
    tokens = response.json()
    if "access_token" not in tokens:
        print(f"[EmailListener] Failed to refresh token: {tokens}")
        return None
    return tokens["access_token"]


def check_unread_emails(db):
    from app.models.models import EmailLog, IncomingEmail
    from app.agents.auto_reply_agent import auto_reply  # ✅ Fixed import path
    from app.services.email_sender import send_email

    email_user = os.getenv("SMTP_USER")
    if not email_user:
        print("[EmailListener] Skipping — SMTP_USER not set")
        return

    try:
        access_token = get_access_token()
        if not access_token:
            print("[EmailListener] Skipping — could not obtain access token")
            return

        auth_string = f"user={email_user}\x01auth=Bearer {access_token}\x01\x01"
        mail = imaplib.IMAP4_SSL(IMAP_HOST)
        mail.authenticate("XOAUTH2", lambda x: auth_string)
        print("[EmailListener] Auth successful!")

        mail.select("INBOX")
        status, messages = mail.search(None, "UNSEEN")

        if status != "OK" or not messages[0]:
            print("[EmailListener] No new emails found.")
            mail.logout()
            return

        for num in messages[0].split():
            try:
                _, data = mail.fetch(num, "(RFC822)")
                raw_msg = email.message_from_bytes(data[0][1])

                # ✅ Extract headers
                sender_raw = _decode_header_value(raw_msg.get("From", ""))
                sender_email = _extract_email_address(sender_raw)
                sender_name = sender_raw.replace(f"<{sender_email}>", "").strip().strip('"')
                subject = _decode_header_value(raw_msg.get("Subject", ""))
                body = _extract_body(raw_msg)
                in_reply_to = raw_msg.get("In-Reply-To", "")
                references = raw_msg.get("References", "")

                # ✅ Try to match to an outbound email via tracking_id
                tracking_id = _parse_tracking_id_from_references(
                    f"{in_reply_to} {references}"
                )

                # ✅ Save to IncomingEmail table
                incoming = IncomingEmail(
                    sender_email=sender_email,
                    sender_name=sender_name,
                    subject=subject,
                    body=body,
                    received_at=datetime.utcnow(),
                    auto_replied=False,
                )
                db.add(incoming)
                db.flush()  # get incoming.id without full commit

                # ✅ Mark original EmailLog as replied
                if tracking_id:
                    original_log = (
                        db.query(EmailLog)
                        .filter(EmailLog.tracking_id == tracking_id)
                        .first()
                    )
                    if original_log and not original_log.is_replied:
                        original_log.is_replied = True
                        original_log.replied_at = datetime.utcnow()

                # ✅ Generate and send AI auto-reply
                try:
                    reply_body = auto_reply(message=body, sender_name=sender_name)
                    send_email(
                        to_email=sender_email,
                        to_name=sender_name,
                        subject=f"Re: {subject}",
                        body=reply_body,
                        )
                    incoming.auto_replied = True
                    print(f"[EmailListener] Auto-replied to {sender_email}")
                except Exception as reply_err:
                    print(f"[EmailListener] Auto-reply failed for {sender_email}: {reply_err}")
                    incoming.auto_replied = False  
                    mail.store(num, '+FLAGS', '\\Seen') 
                    db.commit()
                    
                except Exception as inner_e:
                    print(f"[EmailListener] Error processing message {num}: {inner_e}")
                    db.rollback()
                    mail.logout()
            except Exception as e:
                print(f"[EmailListener] Critical connection error: {e}")
                
    except Exception as e:
        print(f"[EmailListener] Critical connection error: {e}")


def generate_refresh_token():
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    if not client_id or not client_secret:
        print("Error: GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET missing in .env")
        return
    config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    flow = InstalledAppFlow.from_client_config(config, SCOPES)
    credentials = flow.run_local_server(port=0)
    print("\n--- COPY THIS INTO YOUR .env ---")
    print(f"GOOGLE_REFRESH_TOKEN={credentials.refresh_token}")
    print("--------------------------------\n")


if __name__ == "__main__":
    generate_refresh_token()