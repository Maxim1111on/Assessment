from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from supabase import Client
from app.dependencies import get_supabase, get_current_user
from app.models.outreach import OutreachMessageResponse, SendOutreachRequest

router = APIRouter(prefix="/outreach", tags=["outreach"])


@router.get("/{prospect_id}/history", response_model=list[OutreachMessageResponse])
async def get_outreach_history(
    prospect_id: str,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    response = (
        supabase.table("outreach_messages")
        .select("*")
        .eq("prospect_id", prospect_id)
        .order("created_at")
        .execute()
    )
    return response.data or []


@router.post("/send/{prospect_id}", status_code=202)
async def send_outreach(
    prospect_id: str,
    body: SendOutreachRequest,
    background_tasks: BackgroundTasks,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    """Manually trigger outreach for a specific prospect and channel."""
    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        raise HTTPException(status_code=404, detail="Prospect not found")

    from app.services.phase3_outreach.outreach_job import send_outreach_for_prospect

    background_tasks.add_task(
        send_outreach_for_prospect,
        prospect_id,
        body.channel.value,
        body.custom_subject,
        body.custom_body,
    )
    return {"message": "Outreach queued", "prospect_id": prospect_id, "channel": body.channel}
