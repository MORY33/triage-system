import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from seed import seed_messages
from services.triage import run_triage, backfill_embeddings

from routes import voice, triage, messages, issues, deadlines, notifications, rules, stats

app = FastAPI(title="Nava Triage")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in [voice, triage, messages, issues, deadlines, notifications, rules, stats]:
    app.include_router(r.router)


@app.on_event("startup")
async def startup():
    init_db()
    seed_messages()
    asyncio.create_task(backfill_embeddings())
    asyncio.create_task(run_triage())


@app.get("/health")
def health():
    return {"status": "ok"}
