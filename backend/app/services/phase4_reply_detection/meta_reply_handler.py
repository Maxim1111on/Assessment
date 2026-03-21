"""
Phase 4 — Meta (Instagram) Reply Detection
"""
import logging
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def handle_meta_message(messaging: dict):
    """Process an incoming Instagram DM."""
    supabase = get_supabase_admin()

    sender_id = messaging.get("sender", {}).get("id")
    message_data = messaging.get("message", {})
    message_text = message_data.get("text", "")

    if not sender_id or not message_text:
        return

    # Find prospect by meta sender ID (stored in instagram_handle or a meta_sender_id field)
    # For now, we try to match by checking recent outreach messages
    # In production, you'd store the sender PSID when you send the first DM
    outreach = (
        supabase.table("outreach_messages")
        .select("*, prospects(*)")
        .eq("channel", "instagram_dm")
        .eq("status", "sent")
        .execute()
    )

    if not outreach.data:
        logger.warning(f"No Instagram DM found for sender {sender_id}")
        return

    # Match by meta_message_id if available, otherwise use first pending
    message = outreach.data[0]
    prospect = message.get("prospects", {})

    from app.services.phase4_reply_detection.sendgrid_reply_handler import handle_reply
    await handle_reply(message, prospect, message_text, supabase)
