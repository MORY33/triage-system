from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from sqlmodel import Session, select

from database import get_session
from models import Message, Issue, PriorityEnum, Deadline, AdminNote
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
    deadlines = session.exec(select(Deadline).where(Deadline.issue_id == issue_id)).all()
    admin_notes = session.exec(
        select(AdminNote).where(AdminNote.issue_id == issue_id).order_by(AdminNote.created_at)
    ).all()
    return {"issue": issue, "messages": messages, "deadlines": deadlines, "admin_notes": admin_notes}


class MessageReply(BaseModel):
    message_id: int
    final_reply: str


class ResolveRequest(BaseModel):
    final_action: str
    edited_replies: list[MessageReply] = []
    selected_message_ids: list[int] | None = None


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

    selected = set(body.selected_message_ids) if body.selected_message_ids is not None else None

    # Mark each message as sent or not based on selection
    all_messages = session.exec(select(Message).where(Message.issue_id == issue_id)).all()
    for msg in all_messages:
        msg.reply_sent = selected is None or msg.id in selected
        session.add(msg)

    for edited in body.edited_replies:
        msg = session.get(Message, edited.message_id)
        if msg and msg.issue_id == issue_id:
            original_draft = msg.draft_reply or ""
            msg.draft_reply = edited.final_reply
            session.add(msg)
            if selected is None or edited.message_id in selected:
                background_tasks.add_task(
                    generate_rule, issue_id, original_draft, edited.final_reply
                )

    session.commit()
    return {"status": "resolved"}


@router.post("/issues/{issue_id}/reopen")
def reopen_issue(issue_id: int, session: Session = Depends(get_session)):
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    issue.status = "OPEN"
    issue.updated_at = datetime.utcnow()
    session.add(issue)

    for msg in session.exec(select(Message).where(Message.issue_id == issue_id)).all():
        msg.reply_sent = False
        session.add(msg)

    session.commit()
    return {"status": "reopened"}


class NoteBody(BaseModel):
    text: str


@router.post("/issues/{issue_id}/notes")
def add_note(issue_id: int, body: NoteBody, session: Session = Depends(get_session)):
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    note = AdminNote(issue_id=issue_id, text=body.text.strip())
    session.add(note)
    session.commit()
    session.refresh(note)
    return note


@router.patch("/issues/{issue_id}/notes/{note_id}")
def edit_note(issue_id: int, note_id: int, body: NoteBody, session: Session = Depends(get_session)):
    note = session.get(AdminNote, note_id)
    if not note or note.issue_id != issue_id:
        raise HTTPException(status_code=404, detail="Note not found")
    note.text = body.text.strip()
    note.updated_at = datetime.utcnow()
    session.add(note)
    session.commit()
    return {"status": "updated"}


@router.delete("/issues/{issue_id}/notes/{note_id}")
def delete_note(issue_id: int, note_id: int, session: Session = Depends(get_session)):
    note = session.get(AdminNote, note_id)
    if not note or note.issue_id != issue_id:
        raise HTTPException(status_code=404, detail="Note not found")
    session.delete(note)
    session.commit()
    return {"status": "deleted"}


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
