from sqlmodel import SQLModel, Field
from datetime import datetime, date
from enum import Enum


class ChannelEnum(str, Enum):
    EMAIL = "EMAIL"
    SMS = "SMS"
    VOICEMAIL = "VOICEMAIL"


class PriorityEnum(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class NotificationTypeEnum(str, Enum):
    AUTO_ESCALATION = "AUTO_ESCALATION"
    DEADLINE_WARNING = "DEADLINE_WARNING"
    NEW_RELATED_MESSAGE = "NEW_RELATED_MESSAGE"
    FEEDBACK_LEARNED = "FEEDBACK_LEARNED"


class Message(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    channel: ChannelEnum
    sender: str
    subject: str = ""
    body: str
    status: str = "PENDING"
    issue_id: int | None = Field(default=None, foreign_key="issue.id")
    confidence: float | None = None
    language: str = "pl"
    draft_reply: str = ""
    reply_sent: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Issue(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    priority: PriorityEnum
    category: str
    sender_type: str
    status: str = "OPEN"
    ai_reasoning: str
    suggested_action: str
    embedding_json: str | None = None
    message_count: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class KnowledgeRule(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    rule_text: str
    source_issue_id: int | None = Field(default=None, foreign_key="issue.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Deadline(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    issue_id: int = Field(foreign_key="issue.id")
    deadline_date: date
    description: str
    status: str = "ACTIVE"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Notification(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    issue_id: int | None = Field(default=None, foreign_key="issue.id")
    type: NotificationTypeEnum
    message: str
    read: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AdminNote(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    issue_id: int = Field(foreign_key="issue.id")
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class LLMMetric(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    service: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: int = 0
    estimated_cost_usd: float = 0.0
    message_id: int | None = Field(default=None, foreign_key="message.id")
    step: int | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
