from fastapi import APIRouter
from fastapi.responses import RedirectResponse, HTMLResponse
from pathlib import Path
from app.oauth_helper import get_authorization_url, exchange_code_for_token

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.get("/login")
def login():
    url = get_authorization_url()
    return RedirectResponse(url)

@router.get("/callback")
def callback(code: str):
    try:
        exchange_code_for_token(code)
        return HTMLResponse("""
            <html><body style="font-family:sans-serif;padding:40px;text-align:center">
                <h2 style="color:#10b981">✅ Gmail authorised!</h2>
                <p>Close this tab. AI Mail Agent is connected to Gmail.</p>
            </body></html>
        """)
    except Exception as e:
        return HTMLResponse(f"<html><body><h2>Failed: {e}</h2></body></html>", status_code=400)

@router.get("/status")
def auth_status():
    token_file = Path(__file__).resolve().parent.parent.parent / "token.json"
    if token_file.exists():
        return {"status": "authorised"}
    return {"status": "unauthorised", "message": "Visit /auth/login"}