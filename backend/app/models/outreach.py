from pydantic import BaseModel
from typing import Optional
from enum import Enum
from datetime import datetime


class OutreachChannel(str, Enum):
    email = "email"
    instagram_dm = "instagram_dm"
    linkedin = "linkedin"


class OutreachStatus(str, Enum):
    pending = "pending"
    sent = "sent"
    delivered = "delivered"
    opened = "opened"
    replied = "replied"
    bounced = "bounced"
    failed = "failed"


class OutreachMessageResponse(BaseModel):
    id: str
    prospect_id: str
    channel: OutreachChannel
    status: OutreachStatus
    sequence_step: int
    subject: Optional[str] = None
    body: str
    reply_text: Optional[str] = None
    reply_sentiment: Optional[str] = None
    reply_received_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    opened_at: Optional[datetime] = None
    created_at: datetime


class SendOutreachRequest(BaseModel):
    channel: OutreachChannel
    custom_subject: Optional[str] = None
    custom_body: Optional[str] = None
