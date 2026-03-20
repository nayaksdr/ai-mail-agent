from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import get_db
from app.models.models import EmailLog, IncomingEmail, Campaign

router = APIRouter(tags=["Stats"])

@router.get("/stats")
@router.get("/stats/")
def get_global_stats(db: Session = Depends(get_db)):
    total_sent = db.query(EmailLog).filter(EmailLog.is_followup == False).count()
    total_opened = db.query(EmailLog).filter(
        EmailLog.is_opened == True, EmailLog.is_followup == False
    ).count()
    total_followups = db.query(EmailLog).filter(EmailLog.is_followup == True).count()

    # ✅ Use IncomingEmail as the source of truth for replies
    total_incoming = db.query(IncomingEmail).count()
    total_replied = total_incoming  # every incoming email IS a reply to a campaign

    total_auto_replied = db.query(IncomingEmail).filter(
        IncomingEmail.auto_replied == True
    ).count()

    return {
        "sent": total_sent,
        "opened": total_opened,
        "replied": total_replied,           # ✅ now shows 2350
        "followups_sent": total_followups,
        "incoming": total_incoming,
        "auto_replied": total_auto_replied,
        "open_rate": round((total_opened / total_sent * 100) if total_sent else 0, 1),
        "reply_rate": round((total_replied / total_sent * 100) if total_sent else 0, 1),
    }

@router.get("/stats/campaigns")
def get_campaign_stats(db: Session = Depends(get_db)):
    campaigns = (
        db.query(Campaign).order_by(Campaign.created_at.desc()).limit(10).all()
    )
    result = []
    for c in campaigns:
        logs = (
            db.query(EmailLog)
            .filter(EmailLog.campaign_id == c.id, EmailLog.is_followup == False)
            .all()
        )
        result.append({
            "campaign": c.name,
            "sent": len(logs),
            "opened": sum(1 for l in logs if l.is_opened),
            "replied": sum(1 for l in logs if l.is_replied),
        })
    return result


@router.get("/stats/daily")
def get_daily_stats(
    days: int = Query(default=7, ge=1, le=90),
    db: Session = Depends(get_db),
):
    result = []
    for i in range(days - 1, -1, -1):
        day_start = datetime.utcnow().replace(
            hour=0, minute=0, second=0, microsecond=0
        ) - timedelta(days=i)
        day_end = day_start + timedelta(days=1)

        sent = db.query(EmailLog).filter(
            EmailLog.sent_at >= day_start,
            EmailLog.sent_at < day_end,
            EmailLog.is_followup == False,
        ).count()
            
        opened = db.query(EmailLog).filter(
            EmailLog.opened_at >= day_start,
            EmailLog.opened_at < day_end,
            EmailLog.is_followup == False,   # only count opens for original mails
        ).count()
        
        replied = db.query(IncomingEmail).filter(
            IncomingEmail.received_at >= day_start,
            IncomingEmail.received_at < day_end,
        ).count()

        result.append({
            "date": day_start.strftime("%b %d"),
            "sent": sent,
            "opened": opened,
            "replied": replied,
        })
    return result