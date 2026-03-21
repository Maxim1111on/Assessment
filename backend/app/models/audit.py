from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime


class AuditResponse(BaseModel):
    id: str
    prospect_id: str
    hook_quality_score: Optional[int] = None
    overall_score: Optional[int] = None
    engagement_pattern: Optional[str] = None
    content_type_breakdown: Optional[Dict[str, Any]] = None
    top_weakness: Optional[str] = None
    one_line_insight: Optional[str] = None
    full_audit_text: Optional[str] = None
    posts_analyzed: Optional[int] = None
    audited_at: datetime
    created_at: datetime
