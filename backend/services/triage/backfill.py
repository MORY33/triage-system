import json
import logging

from sqlmodel import Session, select

from database import engine
from models import Issue
from .embeddings import get_embedding

logger = logging.getLogger(__name__)


async def backfill_embeddings() -> int:
    """Generate embeddings for issues that don't have one yet. Returns count."""
    with Session(engine) as session:
        issues = session.exec(
            select(Issue).where(Issue.embedding_json.is_(None))  # type: ignore[union-attr]
        ).all()

        if not issues:
            return 0

        count = 0
        for issue in issues:
            text = f"{issue.title} {issue.ai_reasoning}"
            embedding = await get_embedding(text)
            if embedding:
                issue.embedding_json = json.dumps(embedding)
                session.add(issue)
                count += 1

        session.commit()
        logger.info(f"Backfilled embeddings for {count}/{len(issues)} issues")
        return count
