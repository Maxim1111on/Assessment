from fastapi import APIRouter, Request, BackgroundTasks
import logging

router = APIRouter(prefix="/webhooks/calendly", tags=["webhooks"])
logger = logging.getLogger(__name__)


@router.post("")
async def calendly_webhook(request: Request, background_tasks: BackgroundTasks):
    """Receives Calendly webhook events."""
    payload = await request.json()
    event_type = payload.get("event", "")

    from app.dependencies import get_supabase_admin
    supabase = get_supabase_admin()

    event_uuid = payload.get("payload", {}).get("event", "").split("/")[-1]

    try:
        supabase.table("webhook_events").insert({
            "source": "calendly",
            "external_event_id": event_uuid,
            "payload": payload,
        }).execute()
    except Exception:
        pass  # Duplicate

    if event_type == "invitee.created":
        background_tasks.add_task(process_booking, payload)

    return {"received": True}


async def process_booking(payload: dict):
    from app.services.phase5_booking.calendly_handler import handle_calendly_booking
    try:
        await handle_calendly_booking(payload)
    except Exception as e:
        logger.error(f"Error processing Calendly booking: {e}")
