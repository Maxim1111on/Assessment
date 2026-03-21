from pydantic import BaseModel, EmailStr
from typing import Optional
from enum import Enum
from datetime import datetime
import uuid


class ProspectStatus(str, Enum):
    identified = "identified"
    audited = "audited"
    contacted = "contacted"
    replied = "replied"
    booked = "booked"
    archived = "archived"


class BoardOwner(str, Enum):
    max = "max"
    kathya = "kathya"


class ProspectBase(BaseModel):
    board_owner: BoardOwner
    name: str
    business_name: Optional[str] = None
    niche: Optional[str] = None
    email: Optional[str] = None
    instagram_handle: Optional[str] = None
    instagram_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    website_url: Optional[str] = None
    follower_count: Optional[int] = None
    avg_engagement_rate: Optional[float] = None
    posts_per_week: Optional[float] = None
    source: Optional[str] = "manual"
    notes: Optional[str] = None


class ProspectCreate(ProspectBase):
    status: ProspectStatus = ProspectStatus.identified
    position: int = 0


class ProspectUpdate(BaseModel):
    name: Optional[str] = None
    business_name: Optional[str] = None
    niche: Optional[str] = None
    email: Optional[str] = None
    instagram_handle: Optional[str] = None
    instagram_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    website_url: Optional[str] = None
    follower_count: Optional[int] = None
    avg_engagement_rate: Optional[float] = None
    posts_per_week: Optional[float] = None
    notes: Optional[str] = None
    status: Optional[ProspectStatus] = None


class KanbanMoveRequest(BaseModel):
    status: ProspectStatus
    position: int


class ProspectResponse(ProspectBase):
    id: str
    status: ProspectStatus
    position: int
    last_action_at: Optional[datetime] = None
    contacted_at: Optional[datetime] = None
    replied_at: Optional[datetime] = None
    booked_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
