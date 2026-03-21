from fastapi import APIRouter, Request, HTTPException, Query, BackgroundTasks
from app.config import get_settings
import logging

router = APIRouter(prefix="/webhooks/meta", tags=["webhooks"])
logger = logging.getLogger(__name__)
settings = get_settings()


@router.get("")
async def meta_webhook_verify(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
):
    """Meta webhook verification challenge."""
    if hub_mode == "subscribe" and hub_verify_token == settings.meta_verify_token:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("")
async def meta_webhook(request: Request, background_tasks: BackgroundTasks):
    """Receives Meta (Instagram) messaging webhooks."""
    payload = await request.json()

    from app.dependencies import get_supabase_admin
    supabase = get_supabase_admin()

    for entry in payload.get("entry", []):
        for messaging in entry.get("messaging", []):
            message_id = messaging.get("message", {}).get("mid", "")
            if not message_id:
                continue

            try:
                supabase.table("webhook_events").insert({
                    "source": "meta",
                    "external_event_id": message_id,
                    "payload": messaging,
                }).execute()
            except Exception:
                pass  # Duplicate

            background_tasks.add_task(process_meta_message, messaging)

    return {"received": True}


async def process_meta_message(messaging: dict):
    from app.services.phase4_reply_detection.meta_reply_handler import handle_meta_message
    try:
        await handle_meta_message(messaging)
    except Exception as e:
        logger.error(f"Error processing Meta message: {e}")
