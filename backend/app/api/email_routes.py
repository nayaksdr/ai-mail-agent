from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import EmailLog, IncomingEmail

router = APIRouter(prefix="/emails", tags=["Emails"])


@router.get("/inbox")
@router.get("/incoming")
def get_incoming_emails(db: Session = Depends(get_db)):
    emails = (
        db.query(IncomingEmail)
        .order_by(IncomingEmail.received_at.desc())
        .limit(50).all()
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
            "auto_replied_at": e.auto_replied_at,
            "in_reply_to_tracking_id": e.in_reply_to_tracking_id,
        }
        for e in emails
    ]


# ✅ MUST be before /{email_id}
@router.get("/check-now")
@router.post("/check-now")
def check_now(db: Session = Depends(get_db)):
    from app.services.email_listener import check_unread_emails
    try:
        check_unread_emails(db)
        count = db.query(IncomingEmail).count()
        return {"status": "done", "total_incoming": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
def get_sent_emails(db: Session = Depends(get_db)):
    return db.query(EmailLog).order_by(EmailLog.sent_at.desc()).limit(50).all()


@router.get("/{email_id}")
def get_email_detail(email_id: int, db: Session = Depends(get_db)):
    log = db.query(EmailLog).filter(EmailLog.id == email_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Email not found")
    return log