import os

import httpx
from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from database import get_session
from models import Message, KnowledgeRule, Notification
from services.metrics import per_message_averages, summarize_llm_metrics

router = APIRouter(prefix="/api", tags=["stats"])


@router.get("/stats")
def get_stats(session: Session = Depends(get_session)):
    processed = len(session.exec(select(Message).where(Message.status == "PROCESSED")).all())
    rules = len(session.exec(select(KnowledgeRule)).all())
    unread_notifications = len(
        session.exec(select(Notification).where(Notification.read == False)).all()  # noqa: E712
    )

    # Fetch real usage from OpenRouter API
    api_key = os.getenv("OPENROUTER_API_KEY")
    llm = {"total_cost_usd": 0.0, "limit_usd": None, "remaining_usd": None}
    if api_key:
        try:
            with httpx.Client(timeout=5) as client:
                key_resp = client.get(
                    "https://openrouter.ai/api/v1/auth/key",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
                if key_resp.status_code == 200:
                    key_data = key_resp.json().get("data", {})
                    llm["total_cost_usd"] = key_data.get("usage", 0.0)
                    llm["limit_usd"] = key_data.get("limit")
                    llm["remaining_usd"] = key_data.get("limit_remaining")
        except Exception:
            pass

    triage_summary = summarize_llm_metrics(service="triage")
    triage_avgs = per_message_averages(service="triage")
    llm["triage"] = {
        "total_cost_usd": triage_summary["total_cost_usd"],
        "total_tokens": triage_summary["total_tokens"],
        "total_latency_ms": triage_summary["total_latency_ms"],
        "call_count": triage_summary["call_count"],
        "messages_triaged": triage_summary["message_count"],
        "avg_cost_per_message_usd": triage_avgs["avg_cost_per_message_usd"],
        "avg_latency_per_message_ms": triage_avgs["avg_latency_per_message_ms"],
    }

    return {
        "processed": processed,
        "rules": rules,
        "unread_notifications": unread_notifications,
        "llm": llm,
    }
