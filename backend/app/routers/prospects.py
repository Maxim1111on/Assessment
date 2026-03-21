from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional
from supabase import Client
from app.dependencies import get_supabase, get_current_user
from app.models.prospect import (
    ProspectCreate,
    ProspectUpdate,
    ProspectResponse,
    KanbanMoveRequest,
    BoardOwner,
    ProspectStatus,
)
import uuid

router = APIRouter(prefix="/prospects", tags=["prospects"])


@router.get("", response_model=list[ProspectResponse])
async def list_prospects(
    board_owner: Optional[BoardOwner] = None,
    status: Optional[ProspectStatus] = None,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    query = supabase.table("prospects").select("*").order("status").order("position")

    if board_owner:
        query = query.eq("board_owner", board_owner.value)
    if status:
        query = query.eq("status", status.value)

    response = query.execute()
    return response.data or []


@router.get("/{prospect_id}", response_model=ProspectResponse)
async def get_prospect(
    prospect_id: str,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    response = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Prospect not found")
    return response.data


@router.post("", response_model=ProspectResponse, status_code=201)
async def create_prospect(
    body: ProspectCreate,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    data = body.model_dump(exclude_none=True)
    response = supabase.table("prospects").insert(data).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to create prospect")
    return response.data[0]


@router.patch("/{prospect_id}", response_model=ProspectResponse)
async def update_prospect(
    prospect_id: str,
    body: ProspectUpdate,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    data = body.model_dump(exclude_none=True)
    if not data:
        raise HTTPException(status_code=400, detail="No fields to update")

    response = (
        supabase.table("prospects")
        .update(data)
        .eq("id", prospect_id)
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="Prospect not found")
    return response.data[0]


@router.patch("/{prospect_id}/move", response_model=ProspectResponse)
async def move_prospect(
    prospect_id: str,
    body: KanbanMoveRequest,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    """Move a prospect card to a new column and/or position (drag-and-drop handler)."""
    update_data = {
        "status": body.status.value,
        "position": body.position,
        "last_action_at": "now()",
    }

    # Set timestamp fields based on status transition
    if body.status == ProspectStatus.contacted:
        update_data["contacted_at"] = "now()"
    elif body.status == ProspectStatus.replied:
        update_data["replied_at"] = "now()"
    elif body.status == ProspectStatus.booked:
        update_data["booked_at"] = "now()"

    response = (
        supabase.table("prospects")
        .update(update_data)
        .eq("id", prospect_id)
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="Prospect not found")
    return response.data[0]


@router.delete("/{prospect_id}", status_code=204)
async def delete_prospect(
    prospect_id: str,
    supabase: Client = Depends(get_supabase),
    current_user=Depends(get_current_user),
):
    supabase.table("prospects").delete().eq("id", prospect_id).execute()
