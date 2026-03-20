from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from pathlib import Path
from app.oauth_helper import get_authorization_url, exchange_code_for_token

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.get("/login")
def login():
    """
    Redirect user to Google OAuth consent screen
    """
    try:
        url = get_authorization_url()
        print("Redirecting to Google OAuth:", url)  # debug log
        return RedirectResponse(url=url, status_code=302)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/callback")
def callback(code: str):
    """
    Google OAuth callback → exchange code for token
    """
    try:
        exchange_code_for_token(code)

        return HTMLResponse("""
        <html>
        <body style="font-family:sans-serif;padding:40px;text-align:center">
            <h2 style="color:#10b981">✅ Gmail authorised!</h2>
            <p>You can close this tab now.</p>
            <p>AI Mail Agent is connected to Gmail.</p>
        </body>
        </html>
        """)
    except Exception as e:
        return HTMLResponse(
            f"<html><body><h2>OAuth Failed</h2><p>{e}</p></body></html>",
            status_code=400
        )


@router.get("/status")
def auth_status():
    """
    Check if OAuth token exists
    """
    token_file = Path(__file__).resolve().parent.parent.parent / "token.json"

    if token_file.exists():
        return {
            "status": "authorised",
            "message": "Gmail OAuth connected"
        }

    return {
        "status": "unauthorised",
        "message": "Visit /auth/login"
    }