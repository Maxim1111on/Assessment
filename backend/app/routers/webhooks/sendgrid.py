from fastapi import APIRouter, Request, HTTPException, BackgroundTasks
from app.dependencies import get_supabase_admin
import logging

router = APIRouter(prefix="/webhooks/sendgrid", tags=["webhooks"])
logger = logging.getLogger(__name__)


@router.post("")
async def sendgrid_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Receives SendGrid event webhooks.
    Events: delivered, open, bounce, spamreport, unsubscribe, click, inbound_parse (reply).
    """
    payload = await request.json()
    supabase = get_supabase_admin()

    for event in (payload if isinstance(payload, list) else [payload]):
        event_type = event.get("event", "")
        sg_message_id = event.get("sg_message_id", "").split(".")[0]

        if not sg_message_id:
            continue

        # Log webhook event for idempotency
        try:
            supabase.table("webhook_events").insert({
                "source": "sendgrid",
                "external_event_id": f"{sg_message_id}_{event_type}",
                "payload": event,
            }).execute()
        except Exception:
            pass  # Duplicate — already processed

        background_tasks.add_task(process_sendgrid_event, event, sg_message_id, event_type)

    return {"received": True}


async def process_sendgrid_event(event: dict, sg_message_id: str, event_type: str):
    from app.services.phase4_reply_detection.sendgrid_reply_handler import handle_sendgrid_event
    try:
        await handle_sendgrid_event(event, sg_message_id, event_type)
    except Exception as e:
        logger.error(f"Error processing SendGrid event {event_type} for {sg_message_id}: {e}")
