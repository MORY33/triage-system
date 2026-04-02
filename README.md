# Nava Triage

AI-powered triage for housing cooperatives. Classifies, groups, and prioritizes incoming messages (email, SMS, voicemail) into actionable issues using an agentic LLM loop with tool calling.

## Quick Start

```bash
cp .env.example .env   # fill in OPENROUTER_API_KEY + ELEVENLABS_API_KEY
docker compose up --build
```

| Service | URL |
|---|---|
| API | http://localhost:8000 |
| Docs (Swagger) | http://localhost:8000/docs |
| Dashboard | http://localhost:3000 |

16 test messages auto-load and auto-triage on first startup.

## Environment Variables

| Variable | Required | Default |
|---|---|---|
| `OPENROUTER_API_KEY` | Yes | — |
| `ELEVENLABS_API_KEY` | No | — (voice features disabled without it) |
| `DATABASE_URL` | No | `sqlite:///db.sqlite3` |
| `TRIAGE_MODEL` | No | `anthropic/claude-sonnet-4-6` |
| `TRIAGE_MODEL_COMPLEX` | No | `anthropic/claude-opus-4-6` (5+ open issues) |

## Stack

**Backend:** Python 3.13, FastAPI, SQLModel, Alembic, Poetry  
**Frontend:** React 18, Vite, Tailwind CSS, nginx  
**AI:** OpenRouter (Claude Sonnet/Opus/Haiku), ElevenLabs (TTS/STT), text-embedding-3-small  
**Infra:** Docker Compose, SQLite

## Key Design Decisions

**Agentic tool loop.** The triage agent runs a 6-step max loop with 6 tools (search similar issues, get sender history, extract deadline, escalate priority, link to issue, create issue). It decides which tools to call and when to stop — handles edge cases a single-shot classifier cannot.

**Context injection over RAG.** All open issues are injected into the triage prompt as XML. At <50 issues this gives 100% recall with zero infra overhead. Embeddings are used for similarity search within tool calls, not as primary retrieval.

**Deterministic escalation.** LLM classifies priority for new issues only. Follow-up escalation is server-side: 2nd message → +1 priority, 3rd+ → CRITICAL.

**Feedback loop.** When an admin edits an AI reply before resolving, the diff goes to Haiku to extract a one-sentence rule. Rules accumulate in `KnowledgeRule` and are injected into every subsequent triage — the system learns from corrections without retraining.

**Sequential processing.** Messages triage in FIFO order. Each message sees all previously created issues for correct grouping.

## API Cost

Every LLM call records tokens, latency, and cost in `LLMMetric`. Check `GET /api/stats` for live data.

| Scenario | Est. cost |
|---|---|
| 16-message demo | $0.10–0.25 |
| Single admin, ~100 msg/day | $5–15/month |

## Known Limitations

- No authentication (single-admin MVP)
- No tests
- Polling (10s) instead of WebSocket
- Semantic grouping degrades at ~50+ open issues
- No real SMS/email ingestion — messages via API only
- SQLite (swap to PostgreSQL via `DATABASE_URL`)
