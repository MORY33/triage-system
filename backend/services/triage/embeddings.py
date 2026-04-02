import json
import logging
import math
import os

from openai import AsyncOpenAI

from services.metrics import track_llm_call

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "openai/text-embedding-3-small")


async def get_embedding(text: str) -> list[float] | None:
    """Generate embedding vector via OpenRouter."""
    try:
        api_key = os.getenv("OPENROUTER_API_KEY")
        client = AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
        async with track_llm_call("embeddings", EMBEDDING_MODEL) as tracker:
            response = await client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=text[:8000],
            )
            tracker.response = response
        return response.data[0].embedding
    except Exception as e:
        logger.warning(f"Embedding generation failed: {e}")
        return None


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def parse_embedding(json_str: str | None) -> list[float] | None:
    if not json_str:
        return None
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return None
