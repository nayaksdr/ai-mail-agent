# backend/app/scheduler/followup_scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from app.database import SessionLocal
from app.models.models import EmailLog
from app.services.email_sender import send_email
# ensure this import points to the correct module that contains generate_followup_body:
# If your followup generator is in app.agents.auto_reply_agent, import from there.
# ✅ Fix
from app.agents.auto_reply_agent import generate_followup_body
from datetime import datetime, timedelta
import uuid
from sqlalchemy import or_

scheduler = BackgroundScheduler(timezone="UTC")

FOLLOWUP_AFTER_DAYS = 2   # wait 2 days before first follow-up
MAX_FOLLOWUPS = 3          # maximum follow-ups per lead

def job_check_replies():
    print(f"[{datetime.utcnow()}] Checking for new replies…")
    db = SessionLocal()
    try:
        check_unread = __import__("app.services.email_listener", fromlist=["check_unread_emails"]).check_unread_emails
        check_unread(db)
    except Exception as e:
        print(f"[Scheduler] check_replies error: {e}")
    finally:
        db.close()

def job_send_followups():
    print(f"[{datetime.utcnow()}] Running follow-up check…")
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=FOLLOWUP_AFTER_DAYS)

        # handle followup_count NULL as 0 — filter emails where followup_count is NULL or < MAX_FOLLOWUPS
        pending = (
            db.query(EmailLog)
            .filter(
                EmailLog.is_replied == False,
                EmailLog.is_followup == False,          # only original sends
                EmailLog.sent_at <= cutoff,
                or_(EmailLog.followup_count == None, EmailLog.followup_count < MAX_FOLLOWUPS),
            )
            .all()
        )

        print(f"  → {len(pending)} emails need a follow-up")

        for original in pending:
            try:
                followup_num = (original.followup_count or 0) + 1
                subject = f"Follow-up #{followup_num}: {original.subject}"

                body = generate_followup_body(
                    recipient_name=original.recipient_name,
                    original_subject=original.subject,
                    followup_number=followup_num,
                )

                tracking_id = str(uuid.uuid4())
                result = send_email(
                    to_email=original.recipient_email,
                    to_name=original.recipient_name,
                    subject=subject,
                    body=body,
                    tracking_id=tracking_id,
                    reply_to_message_id=original.message_id,
                )

                followup_log = EmailLog(
                    campaign_id=original.campaign_id,
                    recipient_email=original.recipient_email,
                    recipient_name=original.recipient_name,
                    subject=subject,
                    body=body,
                    tracking_id=tracking_id,
                    message_id=result.get("message_id"),
                    is_followup=True,
                    parent_email_id=original.id,
                )
                db.add(followup_log)

                # Update original counters
                original.followup_count = followup_num
                original.followup_sent = True
                original.last_followup_at = datetime.utcnow()

                db.commit()
                print(f"  → Follow-up #{followup_num} sent to {original.recipient_email}")

            except Exception as inner_e:
                print(f"  [Scheduler] Failed follow-up for {original.recipient_email}: {inner_e}")
                db.rollback()

        print(f"  → Follow-up job done")

    except Exception as e:
        print(f"[Scheduler] send_followups error: {e}")
        db.rollback()
    finally:
        db.close()

# Register jobs
scheduler.add_job(job_check_replies, "interval", minutes=5, id="check_replies")
scheduler.add_job(job_send_followups, "interval", hours=6, id="send_followups")

# IMPORTANT: start the scheduler in your application startup (e.g., import scheduler and call scheduler.start()
# from your main FastAPI app file inside a startup event). Do NOT call scheduler.start() at import time in gunicorn/uvicorn workers
# unless you intentionally want it to auto-start in that process.