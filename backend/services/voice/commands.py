import json
import logging
import os

from openai import AsyncOpenAI
from elevenlabs.client import AsyncElevenLabs
from sqlmodel import Session, select

from models import Issue
from services.metrics import track_llm_call
from services.voice.skills import SKILL_TOOLS, _SKILL_MAP

logger = logging.getLogger(__name__)


async def transcribe_audio(file_bytes: bytes) -> str:
    client = AsyncElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY", "").strip())
    result = await client.speech_to_text.convert(
        model_id="scribe_v1",
        file=file_bytes,
        language_code="pl",
    )
    return result.text


async def parse_and_execute_voice_command(
    transcript: str, session: Session
) -> dict:
    open_issues = list(session.exec(select(Issue).where(Issue.status == "OPEN")).all())

    issues_ctx = "\n".join(
        f"  ID={i.id}: [{i.priority.value}] {i.title} (kategoria: {i.category})"
        for i in open_issues
    )

    api_key = os.getenv("OPENROUTER_API_KEY")
    client = AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

    async with track_llm_call("voice_command", "anthropic/claude-haiku-4-5") as tracker:
        response = await client.chat.completions.create(
            model="anthropic/claude-haiku-4-5",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Jesteś asystentem administratora wspólnoty mieszkaniowej. "
                        "Na podstawie polecenia głosowego wybierz i wywołaj odpowiednią akcję.\n\n"
                        f"OTWARTE ZGŁOSZENIA:\n{issues_ctx or '(brak otwartych zgłoszeń)'}\n\n"
                        "Dopasuj polecenie do odpowiedniego zgłoszenia po tytule/temacie."
                    ),
                },
                {"role": "user", "content": f"Polecenie admina: {transcript}"},
            ],
            tools=SKILL_TOOLS,
            tool_choice="required",
            max_tokens=500,
        )
        tracker.response = response

    choice = response.choices[0]

    if not choice.message.tool_calls:
        return {
            "action": "unknown",
            "issue_id": None,
            "confirmation": "Nie rozpoznano polecenia. Spróbuj ponownie.",
        }

    tool_call = choice.message.tool_calls[0]
    skill_name = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments)
    except json.JSONDecodeError:
        args = {}

    skill = _SKILL_MAP.get(skill_name)
    if not skill:
        return {
            "action": skill_name,
            "issue_id": None,
            "confirmation": f"Nieznana akcja: {skill_name}",
        }

    confirmation, issue_id = skill.execute(args, session)
    return {
        "action": skill_name,
        "issue_id": issue_id,
        "confirmation": confirmation,
    }
