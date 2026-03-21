"""
Phase 5 — Booking Detection
The booking link is embedded in every outreach email.
When someone books, you move the card to Booked manually on the board
(free Calendly doesn't support webhooks).

This file handles the confirmation email to the prospect after booking —
triggered manually from the card, or if you later upgrade to Calendly Standard.
"""
import logging
import resend
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def send_booking_confirmation(invitee_name: str, invitee_email: str, scheduled_at: str):
    """Send a confirmation email to the prospect after a call is booked."""
    resend.api_key = settings.resend_api_key

    body = f"""Hi {invitee_name},

Your strategy call is confirmed!

Time: {scheduled_at}

You'll receive a calendar invite with the video call link shortly.

Looking forward to speaking with you!

The Hypnotiic Team"""

    try:
        resend.Emails.send({
            "from": settings.email_from,
            "to": [invitee_email],
            "subject": "Your call is confirmed!",
            "text": body,
        })
        logger.info(f"Booking confirmation sent to {invitee_email}")
    except Exception as e:
        logger.error(f"Booking confirmation failed: {e}")


async def handle_calendly_booking(payload: dict):
    """
    Optional: handles Calendly webhook if you upgrade to Standard ($10/month).
    On free plan this never fires — you just move the card manually.
    """
    from app.dependencies import get_supabase_admin
    supabase = get_supabase_admin()

    invitee = payload.get("payload", {})
    event_uri = invitee.get("event", "")
    event_id = event_uri.split("/")[-1] if event_uri else ""
    scheduled_at = invitee.get("event_start_time", "")
    invitee_email = invitee.get("email", "")
    invitee_name = invitee.get("name", "Unknown")

    # Match prospect by email
    prospect = None
    if invitee_email:
        result = supabase.table("prospects").select("*").eq("email", invitee_email).execute()
        prospect = result.data[0] if result.data else None

    # Save booking record
    booking_data = {k: v for k, v in {
        "calendly_event_id": event_id,
        "event_uri": event_uri,
        "scheduled_at": scheduled_at,
        "invitee_email": invitee_email,
        "invitee_name": invitee_name,
        "prospect_id": prospect["id"] if prospect else None,
    }.items() if v}

    try:
        supabase.table("bookings").insert(booking_data).execute()
    except Exception as e:
        logger.error(f"Failed to save booking: {e}")

    # Move card to Booked
    if prospect:
        supabase.table("prospects").update({
            "status": "booked",
            "booked_at": "now()",
            "last_action_at": "now()",
            "calendly_event_id": event_id,
        }).eq("id", prospect["id"]).execute()

    # Send confirmation to prospect
    if invitee_email:
        await send_booking_confirmation(invitee_name, invitee_email, scheduled_at)

    logger.info(f"Booking processed for {invitee_name}")
