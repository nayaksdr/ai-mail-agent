"""
main.py
Path: backend/main.py
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.api import stats_routes  
from app.database import engine, get_db
from app.models.models import Base, EmailLog, IncomingEmail, Campaign
from app.api import campaign_routes, email_routes, tracking_routes, ai_routes
from app.api.auth_routes import router as auth_router
from app.scheduler.followup_scheduler import scheduler
from app.api.tracking_routes import router as tracking_router
# ── Create DB tables ──────────────────────────────────────────────────────────
Base.metadata.create_all(bind=engine)


# ── Lifespan (startup / shutdown) ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    scheduler.start()
    print("✅ Scheduler started")

    # OAuth token check — tells you immediately if auth/login is needed
    try:
        from app.oauth_helper import get_access_token
        get_access_token()
        print("✅ Gmail OAuth token found — email sending ready")
    except RuntimeError:
        print(
            "\n⚠️  Gmail not authorised yet.\n"
            "   Open http://localhost:8000/auth/login in your browser\n"
            "   and sign in with your Gmail account to enable email sending.\n"
        )

    yield

    # ── Shutdown ──────────────────────────────────────────────────────────────
    scheduler.shutdown()
    print("🛑 Scheduler stopped")


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Mail Agent API",
    version="2.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(campaign_routes.router)
app.include_router(email_routes.router)
app.include_router(tracking_routes.router)  # ✅ only once — prefix=/track
app.include_router(ai_routes.router)
app.include_router(auth_router)             # /auth/login  /auth/callback  /auth/status
app.include_router(stats_routes.router) 
# ── Stats ─────────────────────────────────────────────────────────────────────

@app.get("/stats")
def get_global_stats(db: Session = Depends(get_db)):
    try:
        total_sent         = db.query(EmailLog).filter(EmailLog.is_followup == False).count()
        total_opened       = db.query(EmailLog).filter(EmailLog.is_opened   == True, EmailLog.is_followup == False).count()
        total_replied      = db.query(EmailLog).filter(EmailLog.is_replied  == True, EmailLog.is_followup == False).count()
        total_followups    = db.query(EmailLog).filter(EmailLog.is_followup == True).count()
        total_incoming     = db.query(IncomingEmail).count()
        total_auto_replied = db.query(IncomingEmail).filter(IncomingEmail.auto_replied == True).count()

        return {
            "sent":           total_sent,
            "opened":         total_opened,
            "replied":        total_replied,
            "followups_sent": total_followups,
            "incoming":       total_incoming,
            "auto_replied":   total_auto_replied,
            "open_rate":  round((total_opened  / total_sent * 100) if total_sent else 0, 1),
            "reply_rate": round((total_replied / total_sent * 100) if total_sent else 0, 1),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats/campaigns")
def get_campaign_stats(db: Session = Depends(get_db)):
    try:
        campaigns = (
            db.query(Campaign)
            .order_by(Campaign.created_at.desc())
            .limit(10)
            .all()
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
                "sent":     len(logs),
                "opened":   sum(1 for l in logs if l.is_opened),
                "replied":  sum(1 for l in logs if l.is_replied),
            })
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats/daily")
def get_daily_stats(days: int = 7, db: Session = Depends(get_db)):
    try:
        result = []
        for i in range(days - 1, -1, -1):
            day_start = datetime.utcnow().replace(
                hour=0, minute=0, second=0, microsecond=0
            ) - timedelta(days=i)
            day_end = day_start + timedelta(days=1)

            result.append({
                "date": day_start.strftime("%b %d"),
                "sent": db.query(EmailLog).filter(
                    EmailLog.sent_at    >= day_start,
                    EmailLog.sent_at    <  day_end,
                    EmailLog.is_followup == False,
                ).count(),
                "opened": db.query(EmailLog).filter(
                    EmailLog.opened_at >= day_start,
                    EmailLog.opened_at <  day_end,
                ).count(),
                "replied": db.query(IncomingEmail).filter(
                    IncomingEmail.received_at >= day_start,
                    IncomingEmail.received_at <  day_end,
                ).count(),
            })
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.on_event("startup")
def start_jobs():
    if not scheduler.running:
        scheduler.start()
# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/")
def health():
    return {"status": "ok", "message": "AI Mail Agent running"}