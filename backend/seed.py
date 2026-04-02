import json
import os
from sqlmodel import Session, select
from database import engine
from models import Message, ChannelEnum
from utils import extract_voicemail_confidence, detect_language

CHANNEL_MAP = {
    "Email": ChannelEnum.EMAIL,
    "SMS": ChannelEnum.SMS,
    "Voicemail": ChannelEnum.VOICEMAIL,
}


def seed_messages():
    with Session(engine) as session:
        if session.exec(select(Message)).first():
            return
        data_path = os.path.join(os.path.dirname(__file__), "data.json")
        with open(data_path) as f:
            messages = json.load(f)
        for m in messages:
            msg = Message(
                channel=CHANNEL_MAP[m["kanal"]],
                sender=m["od"],
                subject=m["temat"] or "",
                body=m["tresc"],
                confidence=extract_voicemail_confidence(m["tresc"]) if CHANNEL_MAP[m["kanal"]] == ChannelEnum.VOICEMAIL else None,
                language=detect_language(f"{m['temat'] or ''} {m['tresc']}"),
            )
            session.add(msg)
        session.commit()
