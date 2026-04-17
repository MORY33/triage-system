from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import text
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///db.sqlite3")
engine = create_engine(DATABASE_URL, echo=False)


def init_db():
    SQLModel.metadata.create_all(engine)
    # Safe migration: add reply_sent column if it doesn't exist yet
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE message ADD COLUMN reply_sent BOOLEAN DEFAULT FALSE"))
            conn.commit()
        except Exception:
            pass  # Column already exists


def get_session():
    with Session(engine) as session:
        yield session
