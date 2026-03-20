from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base   # IMPORTANT: use Base from database


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    subject = Column(String)
    body = Column(Text)
    excel_export_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # FIX: EmailLog expects this
    emails = relationship("EmailLog", back_populates="campaign")


class EmailLog(Base):
    """Tracks every outbound email (original + follow-ups)."""

    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True, index=True)

    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=True)

    recipient_email = Column(String(255), nullable=False)
    recipient_name = Column(String(255), nullable=False)

    subject = Column(String(500))
    body = Column(Text)

    sent_at = Column(DateTime, default=datetime.utcnow)

    # Open tracking
    is_opened = Column(Boolean, default=False)
    opened_at = Column(DateTime, nullable=True)
    open_count = Column(Integer, default=0)

    # Reply tracking
    is_replied = Column(Boolean, default=False)
    replied_at = Column(DateTime, nullable=True)

    # Follow-up tracking
    followup_sent = Column(Boolean, default=False)
    followup_count = Column(Integer, default=0)
    last_followup_at = Column(DateTime, nullable=True)

    # Email IDs
    tracking_id = Column(String(100), unique=True, index=True)
    message_id = Column(String(500), nullable=True)

    is_followup = Column(Boolean, default=False)

    parent_email_id = Column(Integer, ForeignKey("email_logs.id"), nullable=True)

    # relationship to Campaign
    campaign = relationship("Campaign", back_populates="emails")

    # self relationship for followups
    parent_email = relationship(
        "EmailLog",
        remote_side=[id],
        backref="followups"
    )


class IncomingEmail(Base):
    """Every reply / inbound mail received."""

    __tablename__ = "incoming_emails"

    id = Column(Integer, primary_key=True, index=True)

    sender_email = Column(String(255))
    sender_name = Column(String(255), nullable=True)

    subject = Column(String(500))
    body = Column(Text)

    received_at = Column(DateTime, default=datetime.utcnow)

    in_reply_to_tracking_id = Column(String(100), nullable=True)

    auto_replied = Column(Boolean, default=False)
    auto_reply_body = Column(Text, nullable=True)
    auto_replied_at = Column(DateTime, nullable=True)
    message_uid = Column(String, nullable=True, unique=True, index=True)