"""
oauth_helper.py
Path: backend/app/oauth_helper.py   ← EXACT location required

Used by:
  - backend/app/services/email_sender.py
  - backend/app/scheduler/ (IMAP listener)
"""

import os
import json
import base64
import logging
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

logger = logging.getLogger(__name__)

CLIENT_ID     = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
REDIRECT_URI  = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/callback")
SMTP_USER     = os.getenv("SMTP_USER")

# Saved next to backend/app/  →  backend/token.json
TOKEN_FILE = Path(__file__).resolve().parent.parent / "token.json"

SCOPES = ["https://mail.google.com/"]

GOOGLE_AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


# ── Token storage ─────────────────────────────────────────────────────────────

def _save_token(data: dict):
    TOKEN_FILE.write_text(json.dumps(data, indent=2))
    logger.info("OAuth token saved → %s", TOKEN_FILE)


def _load_token() -> dict | None:
    if TOKEN_FILE.exists():
        return json.loads(TOKEN_FILE.read_text())
    return None


# ── Public API ────────────────────────────────────────────────────────────────

def get_authorization_url() -> str:
    params = {
        "client_id":     CLIENT_ID,
        "redirect_uri":  REDIRECT_URI,
        "response_type": "code",
        "scope":         " ".join(SCOPES),
        "access_type":   "offline",
        "prompt":        "consent",
    }
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{GOOGLE_AUTH_URL}?{query}"


def exchange_code_for_token(code: str) -> dict:
    resp = requests.post(GOOGLE_TOKEN_URL, data={
        "code":          code,
        "client_id":     CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri":  REDIRECT_URI,
        "grant_type":    "authorization_code",
    })
    resp.raise_for_status()
    token_data = resp.json()
    _save_token(token_data)
    return token_data


def _refresh_access_token(refresh_token: str) -> dict:
    resp = requests.post(GOOGLE_TOKEN_URL, data={
        "client_id":     CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": refresh_token,
        "grant_type":    "refresh_token",
    })
    resp.raise_for_status()
    new_data = resp.json()
    saved = _load_token() or {}
    saved.update(new_data)
    _save_token(saved)
    return saved


def get_access_token() -> str:
    token_data = _load_token()

    if not token_data:
        raise RuntimeError(
            "No OAuth token found. "
            "Open http://localhost:8000/auth/login in your browser "
            "and sign in with your Gmail account."
        )

    if "refresh_token" in token_data:
        try:
            token_data = _refresh_access_token(token_data["refresh_token"])
        except Exception as e:
            logger.warning("Token refresh failed: %s", e)

    access_token = token_data.get("access_token")
    if not access_token:
        raise RuntimeError(
            "Could not get a valid access token. "
            "Re-authorise at http://localhost:8000/auth/login"
        )

    return access_token


def build_xoauth2_string(user_email: str, access_token: str) -> str:
    auth_string = f"user={user_email}\x01auth=Bearer {access_token}\x01\x01"
    return base64.b64encode(auth_string.encode()).decode()