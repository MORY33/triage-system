import json
from datetime import datetime, date

from sqlmodel import Session, select

from models import (
    Deadline, Issue, Message, Notification, NotificationTypeEnum, PriorityEnum,
)
from .config import PRIORITY_ORDER
from .embeddings import get_embedding, cosine_similarity, parse_embedding

SIMILARITY_THRESHOLD = 0.55


async def _tool_search_similar_issues(query: str, session: Session) -> str:
    all_issues = session.exec(select(Issue)).all()
    if not all_issues:
        return "Nie znaleziono podobnych zgłoszeń dla zapytania: " + query

    query_embedding = await get_embedding(query)

    if query_embedding:
        scored = []
        for i in all_issues:
            emb = parse_embedding(i.embedding_json)
            if emb:
                score = cosine_similarity(query_embedding, emb)
                if score >= SIMILARITY_THRESHOLD:
                    scored.append((score, i))
        scored.sort(key=lambda x: x[0], reverse=True)
        if scored:
            lines = [
                f"ID={i.id}: [{i.priority.value}] [{i.status}] {i.title} "
                f"| {i.category} | {i.sender_type} | {i.message_count} wiad. "
                f"(podobieństwo: {score:.0%})"
                for score, i in scored[:6]
            ]
            return "Podobne zgłoszenia:\n" + "\n".join(lines)

    # Fallback: keyword matching
    query_lower = query.lower()
    keywords = query_lower.split()
    matched = [
        i for i in all_issues
        if any(
            kw in i.title.lower() or kw in i.ai_reasoning.lower()
            for kw in keywords
        )
    ]
    if not matched:
        return "Nie znaleziono podobnych zgłoszeń dla zapytania: " + query
    lines = [
        f"ID={i.id}: [{i.priority.value}] [{i.status}] {i.title} "
        f"| {i.category} | {i.sender_type} | {i.message_count} wiad."
        for i in matched[:6]
    ]
    return "Podobne zgłoszenia:\n" + "\n".join(lines)


def _tool_get_sender_history(sender: str, session: Session, exclude_msg_id: int | None = None) -> str:
    query = select(Message).where(Message.sender == sender)
    if exclude_msg_id is not None:
        query = query.where(Message.id != exclude_msg_id)
    msgs = session.exec(query).all()
    if not msgs:
        return f"Brak historii wiadomości od nadawcy: {sender}"
    parts = [f"Historia nadawcy {sender} ({len(msgs)} wiadomości):"]
    for m in msgs:
        issue_info = ""
        if m.issue_id:
            issue = session.get(Issue, m.issue_id)
            if issue:
                issue_info = (
                    f" → Zgłoszenie ID={issue.id}: {issue.title} "
                    f"[{issue.priority.value}] [{issue.status}]"
                )
        parts.append(
            f"- [{m.channel.value}] {m.created_at.strftime('%d.%m.%Y')} "
            f"| {m.subject or m.body[:60]}{issue_info}"
        )
    return "\n".join(parts)


def _tool_extract_deadline(
    deadline_date: str,
    description: str,
    session: Session,
    current_issue_id: int | None,
) -> str:
    if not current_issue_id:
        return (
            "Nie można zapisać deadline — zgłoszenie nie zostało jeszcze utworzone. "
            "Wywołaj najpierw create_issue lub link_to_issue."
        )
    try:
        d = date.fromisoformat(deadline_date)
    except ValueError:
        return f"Nieprawidłowy format daty: {deadline_date}. Użyj YYYY-MM-DD."

    deadline = Deadline(
        issue_id=current_issue_id,
        deadline_date=d,
        description=description,
    )
    session.add(deadline)

    days_until = (d - date.today()).days
    if days_until <= 30:
        notif = Notification(
            issue_id=current_issue_id,
            type=NotificationTypeEnum.DEADLINE_WARNING,
            message=f"Termin za {days_until} dni: {description} (do {deadline_date})",
        )
        session.add(notif)

    session.commit()
    return f"Zapisano deadline: {description} → {deadline_date} (za {days_until} dni)"


def _tool_escalate_priority(
    issue_id: int, new_priority: str, reason: str, session: Session
) -> str:
    issue = session.get(Issue, issue_id)
    if not issue:
        return f"Nie znaleziono zgłoszenia ID={issue_id}"

    old_priority = issue.priority.value
    if PRIORITY_ORDER.index(new_priority) <= PRIORITY_ORDER.index(old_priority):
        return f"Priorytet {new_priority} nie jest wyższy niż obecny {old_priority}. Eskalacja pominięta."

    issue.priority = PriorityEnum(new_priority)
    issue.updated_at = datetime.utcnow()
    session.add(issue)

    notif = Notification(
        issue_id=issue_id,
        type=NotificationTypeEnum.AUTO_ESCALATION,
        message=f"Zgłoszenie #{issue_id} eskalowane {old_priority} → {new_priority}: {reason}",
    )
    session.add(notif)
    session.commit()

    return f"Eskalowano #{issue_id} z {old_priority} do {new_priority}. Powód: {reason}"


def _tool_link_to_issue(
    issue_id: int,
    reasoning: str,
    updated_draft_reply: str | None,
    msg: Message,
    session: Session,
) -> tuple[str, int | None]:
    issue = session.get(Issue, issue_id)
    if not issue:
        return f"Nie znaleziono zgłoszenia ID={issue_id}", None

    issue.message_count += 1
    issue.updated_at = datetime.utcnow()
    issue.ai_reasoning = (
        issue.ai_reasoning
        + f"\n\n--- Nowa wiadomość #{issue.message_count} "
        f"({datetime.utcnow().strftime('%d.%m %H:%M')}) ---\n{reasoning}"
    )
    msg.issue_id = issue_id
    msg.status = "PROCESSED"
    if updated_draft_reply:
        msg.draft_reply = updated_draft_reply
    session.add(issue)
    session.add(msg)

    notif = Notification(
        issue_id=issue_id,
        type=NotificationTypeEnum.NEW_RELATED_MESSAGE,
        message=f"Nowa powiązana wiadomość do zgłoszenia #{issue_id}: {issue.title}",
    )
    session.add(notif)
    session.commit()

    return f"Powiązano wiadomość z zgłoszeniem #{issue_id}: {issue.title}", issue_id


async def _tool_create_issue(
    title: str,
    priority: str,
    category: str,
    sender_type: str,
    suggested_action: str,
    draft_reply: str,
    reasoning: str,
    msg: Message,
    session: Session,
) -> tuple[str, int | None]:
    embedding = await get_embedding(f"{title} {reasoning}")

    issue = Issue(
        title=title,
        priority=PriorityEnum(priority),
        category=category,
        sender_type=sender_type,
        ai_reasoning=reasoning,
        suggested_action=suggested_action,
        embedding_json=json.dumps(embedding) if embedding else None,
        message_count=1,
    )
    session.add(issue)
    session.flush()

    msg.issue_id = issue.id
    msg.status = "PROCESSED"
    msg.draft_reply = draft_reply
    session.add(msg)
    session.commit()

    return f"Utworzono zgłoszenie #{issue.id}: {title} [{priority}]", issue.id
