"""
campaign_routes.py
Path: backend/app/api/campaign_routes.py

Changes from original:
  - _send_bulk now catches RuntimeError from OAuth token missing
    and logs a clear actionable message instead of a cryptic crash.
  - Everything else is identical to your original.
"""

from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
import uuid

from app.database import get_db
from app.models.models import Campaign, EmailLog
from app.services.email_sender import send_email
from app.services.excel_export import export_recipients_to_excel

router = APIRouter(prefix="/campaigns", tags=["Campaigns"])


# ── Pydantic schemas ──────────────────────────────────────────────────────────

class RecipientIn(BaseModel):
    name: str
    email: str


class CampaignCreate(BaseModel):
    campaign_name: str
    subject: str
    body: str
    recipients: List[RecipientIn]


# ── Background task ───────────────────────────────────────────────────────────

def _send_bulk(campaign_id: int, subject: str, body: str, recipients: list):
    from app.database import SessionLocal
    db = SessionLocal()

    try:
        for r in recipients:
            tracking_id = str(uuid.uuid4())
            message_id  = None

            # ✅ Substitute placeholders per recipient BEFORE sending
            first_name = r["name"].split()[0] if r.get("name") else ""
            personalized_subject = (
                subject
                .replace("{name}", r.get("name", ""))
                .replace("{first_name}", first_name)
                .replace("{email}", r.get("email", ""))
            )
            personalized_body = (
                body
                .replace("{name}", r.get("name", ""))
                .replace("{first_name}", first_name)
                .replace("{email}", r.get("email", ""))
            )

            try:
                result = send_email(
                    to_email=r["email"],
                    to_name=r["name"],
                    subject=personalized_subject,   # ✅ was: subject
                    body=personalized_body,          # ✅ was: body
                    tracking_id=tracking_id,
                )
                message_id = result.get("message_id")

            except RuntimeError as e:
                print(
                    "\n⚠️  OAUTH ERROR — emails not sent.\n"
                    f"   Reason : {e}\n"
                    "   Fix    : Open http://localhost:8000/auth/login in your browser\n"
                    "            Sign in with nameleaders2@gmail.com and approve access.\n"
                )
                db.rollback()
                return

            except Exception as e:
                print(f"EMAIL SEND ERROR to {r['email']}: {e}")

            log = EmailLog(
                campaign_id=campaign_id,
                recipient_email=r["email"],
                recipient_name=r["name"],
                subject=personalized_subject,   # ✅ log the personalized version
                body=personalized_body,
                tracking_id=tracking_id,
                message_id=message_id,
            )
            db.add(log)

        db.commit()

    except Exception as e:
        print("Bulk send failed:", e)
        db.rollback()

    finally:
        db.close()

# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/send")
def create_campaign(
    data: CampaignCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    try:
        # 1️⃣ Save campaign
        campaign = Campaign(
            name=data.campaign_name,
            subject=data.subject,
            body=data.body,
        )
        db.add(campaign)
        db.commit()
        db.refresh(campaign)

        recipients_dict = [r.dict() for r in data.recipients]

        # 2️⃣ Export recipients to Excel
        try:
            excel_path = export_recipients_to_excel(data.campaign_name, recipients_dict)
            campaign.excel_export_path = excel_path
            db.commit()
        except Exception as e:
            print("Excel export failed:", e)
            excel_path = None

        # 3️⃣ Queue background email sending
        background_tasks.add_task(
            _send_bulk, campaign.id, data.subject, data.body, recipients_dict
        )

        return {
            "success": True,
            "campaign_id": campaign.id,
            "campaign_name": data.campaign_name,
            "total_recipients": len(recipients_dict),
            "excel_export": excel_path,
            "message": (
                f"Campaign '{data.campaign_name}' started — "
                f"{len(recipients_dict)} emails queued."
            ),
        }

    except Exception as e:
        print("CREATE CAMPAIGN ERROR:", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
def list_campaigns(db: Session = Depends(get_db)):
    campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).all()
    result = []
    for c in campaigns:
        logs = (
            db.query(EmailLog)
            .filter(EmailLog.campaign_id == c.id, EmailLog.is_followup == False)
            .all()
        )
        result.append({
            "id": c.id,
            "name": c.name,
            "subject": c.subject,
            "created_at": c.created_at,
            "total_sent": len(logs),
            "opened": sum(1 for l in logs if l.is_opened),
            "replied": sum(1 for l in logs if l.is_replied),
            "excel_export": c.excel_export_path,
        })
    return result


@router.get("/{campaign_id}/recipients")
def campaign_recipients(campaign_id: int, db: Session = Depends(get_db)):
    logs = (
        db.query(EmailLog)
        .filter(EmailLog.campaign_id == campaign_id)
        .order_by(EmailLog.sent_at.desc())
        .all()
    )
    if not logs:
        raise HTTPException(
            status_code=404,
            detail="Campaign not found or no emails sent yet",
        )
    return [
        {
            "id": l.id,
            "name": l.recipient_name,
            "email": l.recipient_email,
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