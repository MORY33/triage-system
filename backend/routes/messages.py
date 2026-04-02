import logging

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from sqlmodel import Session, select

from database import get_session, engine
from models import Message, ChannelEnum
from services.triage import run_agent_triage
from utils import extract_voicemail_confidence, detect_language

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["messages"])


class NewMessageRequest(BaseModel):
    channel: str
    sender: str
    subject: str = ""
    body: str


async def _triage_single(msg_id: int):
    try:
        await run_agent_triage(msg_id)
    except Exception as e:
        logger.error(f"Background triage failed for msg {msg_id}: {e}")


@router.post("/messages")
async def create_message(body: NewMessageRequest, background_tasks: BackgroundTasks):
    try:
        channel = ChannelEnum(body.channel.upper())
    except ValueError:
        raise HTTPException(status_code=422, detail=f"Nieprawidłowy kanał: {body.channel}")

    with Session(engine) as session:
        msg = Message(
            channel=channel,
            sender=body.sender,
            subject=body.subject,
            body=body.body,
            language=detect_language(f"{body.subject} {body.body}"),
            confidence=extract_voicemail_confidence(body.body) if channel == ChannelEnum.VOICEMAIL else None,
        )
        session.add(msg)
        session.commit()
        session.refresh(msg)
        msg_id = msg.id

    background_tasks.add_task(_triage_single, msg_id)
    return {"id": msg_id, "status": "PENDING", "message": "Wiadomość dodana. Triage w toku."}


@router.get("/messages")
def list_messages(session: Session = Depends(get_session)):
    return session.exec(select(Message).order_by(Message.created_at)).all()
