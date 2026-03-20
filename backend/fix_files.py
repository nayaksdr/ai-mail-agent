"""
fix_files.py
Run this from: C:\Users\HP\Desktop\ai-mail-agent\backend
Command: python fix_files.py
"""

import os

BASE = r"C:\Users\HP\Desktop\ai-mail-agent\backend"

# ── email_routes.py ───────────────────────────────────────────────────────────

email_routes = '''\
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import EmailLog, IncomingEmail

router = APIRouter(prefix="/emails", tags=["Emails"])


@router.get("/sent")
def get_sent_emails(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    logs = (
        db.query(EmailLog)
        .order_by(EmailLog.sent_at.desc())
        .offset(skip).limit(limit).all()
    )
    return [
        {
            "id": l.id,
            "campaign_id": l.campaign_id,
            "recipient_name": l.recipient_name,
            "recipient_email": l.recipient_email,
            "subject": l.subject,
            "sent_at": l.sent_at,
            "is_opened": l.is_opened,
            "opened_at": l.opened_at,
            "open_count": l.open_count,
            "is_replied": l.is_replied,
            "replied_at": l.replied_at,
            "followup_count": l.followup_count,
            "is_followup": l.is_followup,
        }
        for l in logs
    ]


@router.get("/inbox")
def get_inbox(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    emails = (
        db.query(IncomingEmail)
        .order_by(IncomingEmail.received_at.desc())
        .offset(skip).limit(limit).all()
    )
    return [
        {
            "id": e.id,
            "sender_email": e.sender_email,
            "sender_name": e.sender_name,
            "subject": e.subject,
            "body": e.body,
            "received_at": e.received_at,
            "auto_replied": e.auto_replied,
            "auto_reply_body": e.auto_reply_body,
            "in_reply_to_tracking_id": e.in_reply_to_tracking_id,
        }
        for e in emails
    ]
'''

# ── auth_routes.py ────────────────────────────────────────────────────────────

auth_routes = '''\
from fastapi import APIRouter
from fastapi.responses import RedirectResponse, HTMLResponse
from pathlib import Path
from app.oauth_helper import get_authorization_url, exchange_code_for_token

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.get("/login")
def login():
    return RedirectResponse(get_authorization_url())


@router.get("/callback")
def callback(code: str):
    try:
        exchange_code_for_token(code)
        return HTMLResponse("""
            <html><body style="font-family:sans-serif;padding:40px;text-align:center">
                <h2 style="color:#10b981">&#x2705; Gmail authorised successfully!</h2>
                <p>You can close this tab. AI Mail Agent is connected to Gmail.</p>
            </body></html>
        """)
    except Exception as e:
        return HTMLResponse(
            f"<html><body style='padding:40px'><h2 style='color:red'>Failed: {e}</h2></body></html>",
            status_code=400
        )


@router.get("/status")
def auth_status():
    token_file = Path(__file__).resolve().parent.parent.parent / "token.json"
    if token_file.exists():
        return {"status": "authorised", "message": "Gmail OAuth token found."}
    return {"status": "unauthorised", "message": "Visit /auth/login to connect Gmail."}
'''

# ── Write files ───────────────────────────────────────────────────────────────

files = {
    os.path.join(BASE, "app", "api", "email_routes.py"): email_routes,
    os.path.join(BASE, "app", "api", "auth_routes.py"):  auth_routes,
}

for path, content in files.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"OK  {path}")

print("\nAll files written. Now run: uvicorn main:app --reload --port 8000")