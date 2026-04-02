from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session, select

from database import get_session
from models import KnowledgeRule

router = APIRouter(prefix="/api", tags=["rules"])


@router.get("/rules")
def list_rules(session: Session = Depends(get_session)):
    rules = session.exec(
        select(KnowledgeRule).order_by(KnowledgeRule.created_at.desc())
    ).all()
    return rules


@router.post("/rules")
def create_rule(payload: dict, session: Session = Depends(get_session)):
    text = (payload.get("rule_text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="rule_text is required")
    rule = KnowledgeRule(rule_text=text, source_issue_id=None)
    session.add(rule)
    session.commit()
    session.refresh(rule)
    return rule


@router.patch("/rules/{rule_id}")
def update_rule(rule_id: int, payload: dict, session: Session = Depends(get_session)):
    rule = session.get(KnowledgeRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    if "rule_text" in payload:
        rule.rule_text = payload["rule_text"]
    session.add(rule)
    session.commit()
    session.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}")
def delete_rule(rule_id: int, session: Session = Depends(get_session)):
    rule = session.get(KnowledgeRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    session.delete(rule)
    session.commit()
    return {"status": "deleted"}
