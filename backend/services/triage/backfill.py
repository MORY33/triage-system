import json
import logging
import os

from openai import AsyncOpenAI
from sqlmodel import Session, select

from database import engine
from models import Issue
from .embeddings import EMBEDDING_MODEL
from services.metrics import track_llm_call

logger = logging.getLogger(__name__)


async def backfill_embeddings() -> int:
    """Generate embeddings for issues that don't have one yet. Returns count."""
    with Session(engine) as session:
        issues = session.exec(
            select(Issue).where(Issue.embedding_json.is_(None))  # type: ignore[union-attr]
        ).all()

        if not issues:
            return 0

        texts = [f"{i.title} {i.ai_reasoning}" for i in issues]

        try:
            api_key = os.getenv("OPENROUTER_API_KEY")
            client = AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
            async with track_llm_call("embeddings", EMBEDDING_MODEL) as tracker:
                response = await client.embeddings.create(
                    model=EMBEDDING_MODEL,
                    input=[t[:8000] for t in texts],
                )
                tracker.response = response
            embeddings = [item.embedding for item in response.data]
        except Exception as e:
            logger.warning(f"Batch embedding generation failed: {e}")
            return 0

        count = 0
        for issue, embedding in zip(issues, embeddings):
            issue.embedding_json = json.dumps(embedding)
            session.add(issue)
            count += 1

        session.commit()
        logger.info(f"Backfilled embeddings for {count}/{len(issues)} issues (1 batch call)")
        return count
