from fastapi import APIRouter
from pydantic import BaseModel
from app.services.ai_service import auto_reply, generate_followup_body

router = APIRouter(prefix="/ai", tags=["AI"])


class ReplyRequest(BaseModel):
    message: str
    sender_name: str = ""


class FollowupRequest(BaseModel):
    recipient_name: str
    original_subject: str
    followup_number: int = 1


@router.post("/reply")
def generate_reply(data: ReplyRequest):
    reply = auto_reply(data.message, data.sender_name)
    return {"reply": reply}


@router.post("/followup")
def generate_followup(data: FollowupRequest):
    body = generate_followup_body(
        data.recipient_name, data.original_subject, data.followup_number
    )
    return {"body": body}
