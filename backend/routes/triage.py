import os

from fastapi import APIRouter
from sqlmodel import Session, select

from database import engine
from models import Message, Issue, KnowledgeRule, Deadline, Notification
from services.triage import run_triage

router = APIRouter(prefix="/api", tags=["triage"])


@router.post("/triage")
async def trigger_triage(model: str = os.getenv("TRIAGE_MODEL", "anthropic/claude-sonnet-4-6")):
    return await run_triage(model=model)


@router.post("/reset")
async def reset_and_retriage():
    with Session(engine) as session:
        for row in session.exec(select(Notification)).all():
            session.delete(row)
        for row in session.exec(select(Deadline)).all():
            session.delete(row)
        for row in session.exec(select(KnowledgeRule)).all():
            session.delete(row)
        for row in session.exec(select(Issue)).all():
            session.delete(row)
        for msg in session.exec(select(Message)).all():
            msg.status = "PENDING"
            msg.issue_id = None
            session.add(msg)
        session.commit()

    return await run_triage()
