from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from supabase import Client
from app.dependencies import get_supabase, get_current_user
from app.models.audit import AuditResponse

router = APIRouter(prefix="/audits", tags=["audits"])


@router.get("/{prospect_id}", response_model=AuditResponse)
async def get_audit(
    prospect_id: str,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    response = (
        supabase.table("audits")
        .select("*")
        .eq("prospect_id", prospect_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="No audit found for this prospect")
    return response.data[0]


@router.post("/trigger/{prospect_id}", status_code=202)
async def trigger_audit(
    prospect_id: str,
    background_tasks: BackgroundTasks,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    """Manually trigger a content audit for a prospect."""
    # Verify prospect exists
    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        raise HTTPException(status_code=404, detail="Prospect not found")

    # Import here to avoid circular imports
    from app.services.phase2_audit.audit_job import run_audit_for_prospect

    background_tasks.add_task(run_audit_for_prospect, prospect_id)
    return {"message": "Audit triggered", "prospect_id": prospect_id}
