import logging
import time
from contextlib import asynccontextmanager

from sqlmodel import Session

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
    message_id: int | None = None,
    step: int | None = None,
) -> None:
    """Fire-and-forget: write one metric row. Never raises."""
    try:
        cost = _estimate_cost(model, prompt_tokens, completion_tokens)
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
        if resp is None:
            return
        usage = getattr(resp, "usage", None)
        record_llm_metric(
            service=service,
            model=model,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
            latency_ms=latency_ms,
            message_id=message_id,
            step=step,
        )
