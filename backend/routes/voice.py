import logging

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.responses import Response
from sqlmodel import Session

from database import get_session
from services.voice import generate_briefing_audio, transcribe_audio, parse_and_execute_voice_command

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["voice"])


@router.get("/briefing")
async def get_briefing():
    try:
        audio = await generate_briefing_audio()
        return Response(
            content=audio,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "inline; filename=briefing.mp3",
                "Cache-Control": "no-store",
            },
        )
    except Exception as e:
        logger.error(f"Briefing generation failed: {e}")
        raise HTTPException(status_code=503, detail="Voice briefing unavailable")


@router.post("/voice-command")
async def voice_command(audio: UploadFile = File(...), session: Session = Depends(get_session)):
    file_bytes = await audio.read()
    try:
        transcript = await transcribe_audio(file_bytes)
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=502, detail=f"Transkrypcja nieudana: {e}")

    try:
        result = await parse_and_execute_voice_command(transcript, session)
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        raise HTTPException(status_code=502, detail=f"Nie udało się przetworzyć polecenia: {e}")

    return {"transcript": transcript, **result}
