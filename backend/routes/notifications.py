from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session, select

from database import get_session
from models import Notification

router = APIRouter(prefix="/api", tags=["notifications"])


@router.get("/notifications")
def list_notifications(session: Session = Depends(get_session)):
    return session.exec(
        select(Notification)
        .where(Notification.read == False)  # noqa: E712
        .order_by(Notification.created_at.desc())
    ).all()


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, session: Session = Depends(get_session)):
    notif = session.get(Notification, notif_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.read = True
    session.add(notif)
    session.commit()
    return {"status": "read"}
