from fastapi import APIRouter, Request, BackgroundTasks
from app.dependencies import get_supabase_admin
import logging

router = APIRouter(prefix="/webhooks/resend", tags=["webhooks"])
logger = logging.getLogger(__name__)


@router.post("")
async def resend_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Receives Resend email event webhooks.
    Set this URL in Resend dashboard → Webhooks:
      https://your-backend.com/api/webhooks/resend

    Events handled: email.delivered, email.opened, email.bounced, email.replied
    """
    payload = await request.json()
    supabase = get_supabase_admin()

    event_type = payload.get("type", "")
    data = payload.get("data", {})
    message_id = data.get("email_id", "")

    if not message_id:
        return {"received": True}

    # Log for idempotency
    try:
        supabase.table("webhook_events").insert({
            "source": "sendgrid",  # reusing existing enum value
            "external_event_id": f"{message_id}_{event_type}",
            "payload": payload,
        }).execute()
    except Exception:
        pass  # Already processed

    background_tasks.add_task(process_resend_event, payload, message_id, event_type)
    return {"received": True}


async def process_resend_event(payload: dict, message_id: str, event_type: str):
    from app.services.phase4_reply_detection.sendgrid_reply_handler import handle_sendgrid_event
    try:
        await handle_sendgrid_event(payload.get("data", {}), message_id, event_type)
    except Exception as e:
        logger.error(f"Error processing Resend event {event_type}: {e}")
