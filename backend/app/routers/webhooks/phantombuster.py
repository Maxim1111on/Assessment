from fastapi import APIRouter, Request, BackgroundTasks
import logging

router = APIRouter(prefix="/webhooks/phantombuster", tags=["webhooks"])
logger = logging.getLogger(__name__)


@router.post("")
async def phantombuster_webhook(request: Request, background_tasks: BackgroundTasks):
    """Receives Phantombuster completion webhooks."""
    payload = await request.json()

    from app.dependencies import get_supabase_admin
    supabase = get_supabase_admin()

    container_id = payload.get("id", "")
    try:
        supabase.table("webhook_events").insert({
            "source": "phantombuster",
            "external_event_id": container_id,
            "payload": payload,
        }).execute()
    except Exception:
        pass

    background_tasks.add_task(process_phantombuster_results, payload)
    return {"received": True}


async def process_phantombuster_results(payload: dict):
    from app.services.phase1_discovery.discovery_job import process_phantombuster_export
    try:
        await process_phantombuster_export(payload)
    except Exception as e:
        logger.error(f"Error processing Phantombuster results: {e}")
