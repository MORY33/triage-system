import os
from openai import AsyncOpenAI
from sqlmodel import Session, select

from database import engine
from models import Issue, KnowledgeRule, Message
from services.metrics import track_llm_call


async def generate_rule(issue_id: int, original_reply: str, final_reply: str) -> None:
    with Session(engine) as session:
        issue = session.get(Issue, issue_id)
        if not issue:
            return

        messages = session.exec(
            select(Message).where(Message.issue_id == issue_id).order_by(Message.created_at)
        ).all()
        messages_text = "\n".join(
            f"[{m.channel}] {m.sender}: {m.body}" for m in messages
        )

        api_key = os.getenv("OPENROUTER_API_KEY")
        client = AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

        prompt = (
            f"Zgłoszenie: {issue.title}\n"
            f"Wiadomości od klienta:\n{messages_text}\n\n"
            f"AI zaproponowało odpowiedź: \"{original_reply}\"\n"
            f"Admin poprawił na: \"{final_reply}\"\n\n"
            "Napisz JEDNĄ krótką zasadę (max 1 zdanie, po polsku) jak system ma się zachować "
            "w podobnych sytuacjach w przyszłości. Zasada musi odzwierciedlać poprawkę admina. "
            "Odpowiedz TYLKO samą zasadą, bez wstępu."
        )

        async with track_llm_call("feedback", "anthropic/claude-haiku-4-5") as tracker:
            response = await client.chat.completions.create(
                model="anthropic/claude-haiku-4-5",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
            )
            tracker.response = response

        rule_text = response.choices[0].message.content.strip()
        rule = KnowledgeRule(rule_text=rule_text, source_issue_id=issue_id)
        session.add(rule)

        from models import Notification, NotificationTypeEnum
        notif = Notification(
            issue_id=issue_id,
            type=NotificationTypeEnum.FEEDBACK_LEARNED,
            message=f"Nowa reguła AI nauczona z korekty admina: {rule_text[:80]}",
        )
        session.add(notif)
        session.commit()
