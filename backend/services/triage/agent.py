import asyncio
import json
import logging
import os
import time
from datetime import date, datetime

from openai import AsyncOpenAI
from sqlmodel import Session, select

from database import engine
from models import Issue, KnowledgeRule, Message, PriorityEnum

from .config import MODEL, MAX_STEPS, _pick_model
from .handlers import (
    _tool_create_issue,
    _tool_escalate_priority,
    _tool_extract_deadline,
    _tool_get_sender_history,
    _tool_link_to_issue,
    _tool_search_similar_issues,
)
from .prompts import build_agent_system_prompt, format_message
from .tools import TOOLS
from services.metrics import summarize_llm_metrics, track_llm_call

logger = logging.getLogger(__name__)


async def run_agent_triage(msg_id: int, model: str = MODEL) -> tuple[int | None, bool]:
    """Run agent triage for a single message. Returns (issue_id, was_created)."""
    with Session(engine) as session:
        msg = session.get(Message, msg_id)
        if not msg or msg.status != "PENDING":
            return None, False

        api_key = os.getenv("OPENROUTER_API_KEY")
        client = AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

        open_issues = list(session.exec(select(Issue).where(Issue.status == "OPEN")).all())
        knowledge_rules = list(session.exec(select(KnowledgeRule)).all())

        # Pre-fetch: run deterministic lookups before the agent loop so the LLM
        # has full context on the first call and can often decide in one step.
        prefetch_history = _tool_get_sender_history(msg.sender, session, exclude_msg_id=msg.id)
        search_query = f"{msg.subject or ''} {msg.body[:80]}".strip()
        prefetch_similar = await _tool_search_similar_issues(search_query, session)

        messages = [
            {"role": "system", "content": build_agent_system_prompt(
                open_issues, knowledge_rules, today_date=date.today().isoformat(),
            )},
            {"role": "user", "content": format_message(
                msg,
                sender_history=prefetch_history,
                similar_issues=prefetch_similar,
            )},
        ]

        current_issue_id: int | None = None
        was_created = False

        for step in range(MAX_STEPS):
            step_model = _pick_model(open_issues, step=step, model_override=model)
            try:
                async with track_llm_call("triage", step_model, message_id=msg_id, step=step) as tracker:
                    response = await client.chat.completions.create(
                        model=step_model,
                        messages=messages,
                        tools=TOOLS,
                        tool_choice="auto",
                        max_tokens=2500,
                        extra_body={"cache_control": {"type": "ephemeral"}},
                    )
                    tracker.response = response
            except Exception as e:
                logger.error(f"LLM call failed at step {step} for msg {msg_id}: {e}")
                break

            choice = response.choices[0]

            assistant_msg: dict = {"role": "assistant", "content": choice.message.content or ""}
            if choice.message.tool_calls:
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in choice.message.tool_calls
                ]
            messages.append(assistant_msg)

            if choice.finish_reason != "tool_calls" or not choice.message.tool_calls:
                break

            terminal_this_step = False

            for tool_call in choice.message.tool_calls:
                name = tool_call.function.name
                try:
                    args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                if name in ("create_issue", "link_to_issue") and current_issue_id is not None:
                    tool_result = f"Akcja już wykonana. Istniejące zgłoszenie: #{current_issue_id}"
                elif name == "search_similar_issues":
                    tool_result = await _tool_search_similar_issues(args.get("query", ""), session)
                elif name == "get_sender_history":
                    tool_result = _tool_get_sender_history(
                        args.get("sender", msg.sender), session, exclude_msg_id=msg.id
                    )
                elif name == "extract_deadline":
                    tool_result = _tool_extract_deadline(
                        args.get("deadline_date", ""),
                        args.get("description", ""),
                        session,
                        current_issue_id,
                    )
                elif name == "escalate_priority":
                    tool_result = _tool_escalate_priority(
                        args.get("issue_id", 0),
                        args.get("new_priority", "HIGH"),
                        args.get("reason", ""),
                        session,
                    )
                elif name == "link_to_issue":
                    tool_result, new_id = _tool_link_to_issue(
                        args.get("issue_id", 0),
                        args.get("reasoning", ""),
                        args.get("updated_draft_reply"),
                        msg,
                        session,
                    )
                    if new_id:
                        current_issue_id = new_id
                        was_created = False
                        terminal_this_step = True
                elif name == "create_issue":
                    tool_result, new_id = await _tool_create_issue(
                        args.get("title", "Zgłoszenie"),
                        args.get("priority", "MEDIUM"),
                        args.get("category", "MAINTENANCE"),
                        args.get("sender_type", "RESIDENT"),
                        args.get("suggested_action", ""),
                        args.get("draft_reply", ""),
                        args.get("reasoning", ""),
                        msg,
                        session,
                    )
                    if new_id:
                        current_issue_id = new_id
                        was_created = True
                        terminal_this_step = True
                else:
                    tool_result = f"Nieznane narzędzie: {name}"

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result,
                })

            if current_issue_id and not terminal_this_step:
                break

        if current_issue_id:
            return current_issue_id, was_created

        # Fallback: create minimal issue
        logger.warning(f"Agent triage fallback for msg {msg_id}")
        with Session(engine) as fb_session:
            fb_msg = fb_session.get(Message, msg_id)
            if fb_msg and fb_msg.status == "PENDING":
                fallback = Issue(
                    title=f"Wiadomość od {fb_msg.sender[:40]}",
                    priority=PriorityEnum.MEDIUM,
                    category="ADMIN",
                    sender_type="RESIDENT",
                    ai_reasoning="[Fallback] Agent nie ukończył klasyfikacji.",
                    suggested_action="Przejrzyj wiadomość ręcznie.",
                    message_count=1,
                )
                fb_session.add(fallback)
                fb_session.flush()
                fb_msg.issue_id = fallback.id
                fb_msg.status = "PROCESSED"
                fb_session.add(fb_msg)
                fb_session.commit()
                return fallback.id, True
        return None, False


async def run_triage(model: str = MODEL) -> dict:
    with Session(engine) as session:
        pending_ids = [
            m.id
            for m in session.exec(
                select(Message)
                .where(Message.status == "PENDING")
                .order_by(Message.created_at)
            ).all()
        ]

    if not pending_ids:
        return {"processed": 0, "issues_created": 0, "issues_updated": 0, "model": model}

    run_started_at = datetime.utcnow()
    t0 = time.monotonic()
    sem = asyncio.Semaphore(4)

    async def _bounded(mid: int) -> tuple[int | None, bool]:
        async with sem:
            return await run_agent_triage(mid, model=model)

    results = await asyncio.gather(*[_bounded(mid) for mid in pending_ids])

    issues_created = 0
    issues_updated = 0
    processed = 0
    for issue_id, was_created in results:
        if issue_id is not None:
            processed += 1
            if was_created:
                issues_created += 1
            else:
                issues_updated += 1

    wall_ms = int((time.monotonic() - t0) * 1000)

    summary = summarize_llm_metrics(
        service="triage",
        since=run_started_at,
        message_ids=pending_ids,
    )
    divisor = processed or 1
    total_cost = summary["total_cost_usd"]
    llm_latency_ms = summary["total_latency_ms"]

    logger.info(
        f"run_triage done: {processed} msgs in {wall_ms} ms "
        f"(model={model}, cost=${total_cost:.4f}, tokens={summary['total_tokens']})"
    )

    return {
        "processed": processed,
        "issues_created": issues_created,
        "issues_updated": issues_updated,
        "model": model,
        "triage_total_ms": wall_ms,
        "total_cost_usd": total_cost,
        "total_tokens": summary["total_tokens"],
        "prompt_tokens": summary["prompt_tokens"],
        "completion_tokens": summary["completion_tokens"],
        "llm_latency_ms": llm_latency_ms,
        "llm_call_count": summary["call_count"],
        "avg_cost_per_message_usd": total_cost / divisor,
        "avg_llm_latency_per_message_ms": llm_latency_ms / divisor,
        "avg_wall_ms_per_message": wall_ms / divisor,
    }
