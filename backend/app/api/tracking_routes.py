# backend/app/api/tracking_routes.py
import base64
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models.models import EmailLog

router = APIRouter(prefix="/track", tags=["Tracking"])

# Minimal 1×1 transparent GIF
_PIXEL_B64 = "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
TRACKING_PIXEL = base64.b64decode(_PIXEL_B64)


@router.get("/open/{tracking_id}", include_in_schema=False)
def track_open(tracking_id: str, db: Session = Depends(get_db)):
    """
    Called when recipient's email client loads the invisible image.
    Records the open event and increments open_count.
    """
    email_log = db.query(EmailLog).filter(EmailLog.tracking_id == tracking_id).first()
    if email_log:
        if not email_log.is_opened:
            email_log.is_opened = True
            email_log.opened_at = datetime.utcnow()
        email_log.open_count = (email_log.open_count or 0) + 1
        db.commit()

    headers = {
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Pragma": "no-cache",
        "Content-Length": str(len(TRACKING_PIXEL)),
    }

    return Response(content=TRACKING_PIXEL, media_type="image/gif", headers=headers, status_code=200)

@router.get("/click")
def track_click(url: str, tid: str, db: Session = Depends(get_db)):
    """
    Redirect tracking link:
    /track/click?url=https://example.com&tid=uuid
    """
    from fastapi.responses import RedirectResponse
    from app.models.models import EmailLog
    from datetime import datetime

    email_log = db.query(EmailLog).filter(EmailLog.tracking_id == tid).first()

    if email_log:
        email_log.click_count = (email_log.click_count or 0) + 1
        email_log.last_clicked_at = datetime.utcnow()
        db.commit()

    return RedirectResponse(url)