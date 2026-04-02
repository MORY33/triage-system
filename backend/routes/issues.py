from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from sqlmodel import Session, select

from database import get_session
from models import Message, Issue, PriorityEnum, Deadline
from services.feedback import generate_rule

router = APIRouter(prefix="/api", tags=["issues"])


@router.get("/issues")
def list_issues(session: Session = Depends(get_session)):
    return session.exec(select(Issue).order_by(Issue.created_at.desc())).all()


@router.get("/issues/{issue_id}")
def get_issue(issue_id: int, session: Session = Depends(get_session)):
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    messages = session.exec(select(Message).where(Message.issue_id == issue_id)).all()
    deadlines = session.exec(
        select(Deadline).where(Deadline.issue_id == issue_id)
    ).all()
    return {"issue": issue, "messages": messages, "deadlines": deadlines}


class MessageReply(BaseModel):
    message_id: int
    final_reply: str


class ResolveRequest(BaseModel):
    final_action: str
    edited_replies: list[MessageReply] = []


@router.post("/issues/{issue_id}/resolve")
async def resolve_issue(
    issue_id: int,
    body: ResolveRequest,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    issue.status = "RESOLVED"
    issue.updated_at = datetime.utcnow()
    session.add(issue)

    for edited in body.edited_replies:
        msg = session.get(Message, edited.message_id)
        if msg and msg.issue_id == issue_id:
            original_draft = msg.draft_reply or ""
            msg.draft_reply = edited.final_reply
            session.add(msg)
            background_tasks.add_task(
                generate_rule, issue_id, original_draft, edited.final_reply
            )

    session.commit()
    return {"status": "resolved"}


class PriorityUpdate(BaseModel):
    priority: str


@router.patch("/issues/{issue_id}/priority")
def update_priority(
    issue_id: int,
    body: PriorityUpdate,
    session: Session = Depends(get_session),
):
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    issue.priority = PriorityEnum(body.priority)
    issue.updated_at = datetime.utcnow()
    session.add(issue)
    session.commit()
    return {"status": "updated"}
