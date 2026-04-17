import os

MODEL = os.getenv("TRIAGE_MODEL", "anthropic/claude-sonnet-4-6")
MODEL_COMPLEX = os.getenv("TRIAGE_MODEL_COMPLEX", "anthropic/claude-opus-4-6")
COMPLEX_ISSUES_THRESHOLD = int(os.getenv("TRIAGE_COMPLEX_THRESHOLD", "5"))
MAX_STEPS = 6
PRIORITY_ORDER = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


def _pick_model(open_issues: list, step: int = 0, model_override: str | None = None) -> str:
    """Use cheap model for gathering (step 0), Opus only for the decision step in complex scenarios."""
    base = model_override or MODEL
    if step == 0:
        return base  # Sonnet: just picks which tools to call
    if len(open_issues) >= COMPLEX_ISSUES_THRESHOLD:
        return MODEL_COMPLEX  # Opus: complex decision with many open issues
    return base
