from datetime import datetime, date

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session, select

from database import get_session
from models import Deadline, Issue

router = APIRouter(prefix="/api", tags=["deadlines"])


class DeadlineWithIssue(BaseModel):
    id: int
    issue_id: int
    deadline_date: str
    description: str
    status: str
    created_at: datetime
    issue_title: str
    issue_priority: str


@router.get("/deadlines", response_model=list[DeadlineWithIssue])
def list_deadlines(all: bool = False, session: Session = Depends(get_session)):
    today = date.today()
    deadlines = session.exec(
        select(Deadline).where(Deadline.status == "ACTIVE")
    ).all()
    if not all:
        deadlines = [d for d in deadlines if (d.deadline_date - today).days <= 30]
    deadlines = sorted(deadlines, key=lambda d: d.deadline_date)
    result = []
    for d in deadlines:
        issue = session.get(Issue, d.issue_id)
        result.append(DeadlineWithIssue(
            id=d.id,
            issue_id=d.issue_id,
            deadline_date=d.deadline_date.isoformat(),
            description=d.description,
            status=d.status,
            created_at=d.created_at,
            issue_title=issue.title if issue else f"Zgłoszenie #{d.issue_id}",
            issue_priority=issue.priority.value if issue else "MEDIUM",
        ))
    return result
