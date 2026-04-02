import re
import logging

from langdetect import detect, LangDetectException

logger = logging.getLogger(__name__)


def extract_voicemail_confidence(body: str) -> float | None:
    """Wyciąga pewność transkrypcji z tekstu body, np. 'pewność ~72%' → 0.72"""
    match = re.search(r"pewno[śs][śs]c?\s*[~≈]?\s*(\d+)\s*%", body, re.IGNORECASE)
    if match:
        return int(match.group(1)) / 100
    return None


def detect_language(text: str) -> str:
    """Wykrywa język tekstu, zwraca kod ISO 639-1. Fallback: 'pl'."""
    try:
        return detect(text)
    except LangDetectException:
        logger.warning("Nie udało się wykryć języka, używam 'pl'")
        return "pl"
