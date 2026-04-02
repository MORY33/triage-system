import logging
import os

from openai import AsyncOpenAI
from elevenlabs.client import AsyncElevenLabs
from sqlmodel import Session, select

from database import engine
from models import Deadline, Issue
from services.metrics import track_llm_call

logger = logging.getLogger(__name__)

ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "Tq9w09mAjuFKRAZRcBR5")

_key = os.getenv("ELEVENLABS_API_KEY", "")
logger.info(f"ELEVENLABS_API_KEY loaded: {'sk_...' + _key[-6:] if len(_key) > 6 else 'MISSING/SHORT'}")


async def generate_briefing_text() -> str:
    with Session(engine) as session:
        urgent = session.exec(
            select(Issue).where(
                Issue.status == "OPEN",
                Issue.priority.in_(["HIGH", "CRITICAL"]),
            )
        ).all()

        today = __import__("datetime").date.today()
        upcoming_deadlines = session.exec(
            select(Deadline).where(Deadline.status == "ACTIVE")
        ).all()
        near_deadlines = [
            d for d in upcoming_deadlines
            if 0 <= (d.deadline_date - today).days <= 14
        ]

    if not urgent and not near_deadlines:
        return "Brak pilnych spraw na dziś. Miłego dnia!"

    issues_summary = "\n".join(
        f"- [{i.priority.value}] {i.title} (kategoria: {i.category}, wiadomości: {i.message_count})"
        for i in urgent
    )

    deadlines_summary = ""
    if near_deadlines:
        deadlines_summary = "\n\nZBLIŻAJĄCE SIĘ TERMINY:\n" + "\n".join(
            f"- {d.description} → {d.deadline_date} "
            f"(za {(d.deadline_date - today).days} dni)"
            for d in near_deadlines
        )

    api_key = os.getenv("OPENROUTER_API_KEY")
    client = AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

    async with track_llm_call("briefing", "anthropic/claude-sonnet-4.5") as tracker:
        response = await client.chat.completions.create(
            model="anthropic/claude-sonnet-4.5",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Jesteś asystentem administratora wspólnoty mieszkaniowej. "
                        "Przygotuj naturalne podsumowanie dnia (max 5 zdań) dla administratora budynku. "
                        "Mów wprost co jest pilne i co wymaga natychmiastowej reakcji. "
                        "Wspomnij o zbliżających się terminach jeśli są. "
                        "Nie używaj markdown, list ani formatowania — to tekst do odczytania na głos. "
                        "Odpowiedz TYLKO tekstem odprawy, bez wstępu."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Pilne sprawy na dziś:\n{issues_summary}{deadlines_summary}",
                },
            ],
            max_tokens=400,
        )
        tracker.response = response

    return response.choices[0].message.content.strip()


async def text_to_speech_bytes(text: str) -> bytes:
    client = AsyncElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY", "").strip())

    chunks = []
    async for chunk in client.text_to_speech.convert(
        voice_id=ELEVENLABS_VOICE_ID,
        text=text,
        model_id="eleven_multilingual_v2",
        language_code="pl",
        output_format="mp3_44100_128",
    ):
        chunks.append(chunk)
    return b"".join(chunks)


async def generate_briefing_audio() -> bytes:
    text = await generate_briefing_text()
    return await text_to_speech_bytes(text)
