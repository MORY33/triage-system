import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime

from sqlalchemy import func
from sqlmodel import Session, select

from database import engine
from models import LLMMetric

logger = logging.getLogger(__name__)

# Prices in USD per 1 token (OpenRouter rates)
MODEL_PRICING: dict[str, dict[str, float]] = {
    "anthropic/claude-sonnet-4-6": {
        "prompt": 3.00 / 1_000_000,
        "completion": 15.00 / 1_000_000,
    },
    "anthropic/claude-opus-4-6": {
        "prompt": 15.00 / 1_000_000,
        "completion": 75.00 / 1_000_000,
    },
    "anthropic/claude-sonnet-4.5": {
        "prompt": 3.00 / 1_000_000,
        "completion": 15.00 / 1_000_000,
    },
    "anthropic/claude-haiku-4-5": {
        "prompt": 0.80 / 1_000_000,
        "completion": 4.00 / 1_000_000,
    },
    "openai/text-embedding-3-small": {
        "prompt": 0.02 / 1_000_000,
        "completion": 0.0,
    },
}


def _estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    pricing = MODEL_PRICING.get(model)
    print('estimating')
    if not pricing:
        return 0.0
    return (prompt_tokens * pricing["prompt"]) + (completion_tokens * pricing["completion"])


def record_llm_metric(
    *,
    service: str,
    model: str,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    total_tokens: int = 0,
    latency_ms: int = 0,
    cost_usd: float | None = None,
    message_id: int | None = None,
    step: int | None = None,
) -> None:
    """Fire-and-forget: write one metric row. Never raises."""
    try:
        cost = cost_usd if cost_usd is not None else _estimate_cost(model, prompt_tokens, completion_tokens)
        metric = LLMMetric(
            service=service,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
            estimated_cost_usd=cost,
            message_id=message_id,
            step=step,
        )
        with Session(engine) as session:
            session.add(metric)
            session.commit()
    except Exception as e:
        logger.warning(f"Failed to record LLM metric: {e}")


class _Tracker:
    """Mutable container for the response object."""
    response = None


def summarize_llm_metrics(
    service: str,
    since: datetime | None = None,
    message_ids: list[int] | None = None,
) -> dict:
    """Aggregate LLMMetric rows for a service. Defensive: returns zeros on empty/error."""
    empty = {
        "total_cost_usd": 0.0,
        "total_tokens": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_latency_ms": 0,
        "call_count": 0,
        "message_count": 0,
    }
    try:
        with Session(engine) as session:
            stmt = select(
                func.coalesce(func.sum(LLMMetric.estimated_cost_usd), 0.0),
                func.coalesce(func.sum(LLMMetric.total_tokens), 0),
                func.coalesce(func.sum(LLMMetric.prompt_tokens), 0),
                func.coalesce(func.sum(LLMMetric.completion_tokens), 0),
                func.coalesce(func.sum(LLMMetric.latency_ms), 0),
                func.count(LLMMetric.id),
                func.count(func.distinct(LLMMetric.message_id)),
            ).where(LLMMetric.service == service)
            if since is not None:
                stmt = stmt.where(LLMMetric.created_at >= since)
            if message_ids is not None:
                if not message_ids:
                    return empty
                stmt = stmt.where(LLMMetric.message_id.in_(message_ids))
            row = session.exec(stmt).one()
            cost, total_tok, prompt_tok, comp_tok, latency, calls, msgs = row
            return {
                "total_cost_usd": float(cost or 0.0),
                "total_tokens": int(total_tok or 0),
                "prompt_tokens": int(prompt_tok or 0),
                "completion_tokens": int(comp_tok or 0),
                "total_latency_ms": int(latency or 0),
                "call_count": int(calls or 0),
                "message_count": int(msgs or 0),
            }
    except Exception as e:
        logger.warning(f"Failed to summarize LLM metrics: {e}")
        return empty


def per_message_averages(service: str) -> dict:
    """Average cost and latency per message (summed across all steps of a single message)."""
    empty = {"avg_cost_per_message_usd": 0.0, "avg_latency_per_message_ms": 0.0}
    try:
        with Session(engine) as session:
            stmt = (
                select(
                    func.sum(LLMMetric.estimated_cost_usd),
                    func.sum(LLMMetric.latency_ms),
                )
                .where(LLMMetric.service == service)
                .where(LLMMetric.message_id.is_not(None))
                .group_by(LLMMetric.message_id)
            )
            rows = session.exec(stmt).all()
            if not rows:
                return empty
            n = len(rows)
            avg_cost = sum(float(r[0] or 0.0) for r in rows) / n
            avg_latency = sum(int(r[1] or 0) for r in rows) / n
            return {
                "avg_cost_per_message_usd": avg_cost,
                "avg_latency_per_message_ms": avg_latency,
            }
    except Exception as e:
        logger.warning(f"Failed to compute per-message averages: {e}")
        return empty


@asynccontextmanager
async def track_llm_call(service: str, model: str, message_id: int | None = None, step: int | None = None):
    """Async context manager that times the LLM call and records metrics.

    Usage:
        async with track_llm_call("triage", model, message_id=msg_id, step=0) as tracker:
            response = await client.chat.completions.create(...)
            tracker.response = response
    """
    tracker = _Tracker()
    t0 = time.monotonic()
    try:
        yield tracker
    finally:
        latency_ms = int((time.monotonic() - t0) * 1000)
        resp = tracker.response
        if resp is not None:
            usage = getattr(resp, "usage", None)
            cost_usd: float | None = None
            if usage is not None:
                # OpenRouter returns cost as a non-standard field; the OpenAI SDK
                # stores unknown fields in model_extra (Pydantic v2).
                extra = getattr(usage, "model_extra", None) or {}
                raw_cost = extra.get("cost") or getattr(usage, "cost", None)
                if raw_cost is not None:
                    try:
                        cost_usd = float(raw_cost)
                    except (TypeError, ValueError):
                        pass
            record_llm_metric(
                service=service,
                model=model,
                prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
                completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
                total_tokens=getattr(usage, "total_tokens", 0) or 0,
                latency_ms=latency_ms,
                cost_usd=cost_usd,
                message_id=message_id,
                step=step,
            )
