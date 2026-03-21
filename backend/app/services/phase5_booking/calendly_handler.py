"""
Phase 5 — Booking Detection
Handles Calendly webhook and triggers WhatsApp + email notifications.
"""
import logging
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def handle_calendly_booking(payload: dict):
    """Process a Calendly invitee.created webhook."""
    supabase = get_supabase_admin()

    invitee = payload.get("payload", {})
    event_uri = invitee.get("event", "")
    event_id = event_uri.split("/")[-1] if event_uri else ""
    scheduled_at = invitee.get("event_start_time", invitee.get("scheduled_event", {}).get("start_time", ""))
    invitee_email = invitee.get("email", "")
    invitee_name = invitee.get("name", "Unknown")

    logger.info(f"New booking from {invitee_name} ({invitee_email})")

    # Try to match to a prospect by email
    prospect = None
    if invitee_email:
        result = (
            supabase.table("prospects")
            .select("*")
            .eq("email", invitee_email)
            .execute()
        )
        prospect = result.data[0] if result.data else None

    # Create booking record
    booking_data = {
        "calendly_event_id": event_id,
        "event_uri": event_uri,
        "event_name": invitee.get("event_name", "Strategy Call"),
        "scheduled_at": scheduled_at,
        "invitee_email": invitee_email,
        "invitee_name": invitee_name,
        "prospect_id": prospect["id"] if prospect else None,
    }

    # Remove None values for insert
    booking_data = {k: v for k, v in booking_data.items() if v is not None}

    try:
        booking_result = supabase.table("bookings").insert(booking_data).execute()
        booking = booking_result.data[0] if booking_result.data else {}
    except Exception as e:
        logger.error(f"Failed to create booking record: {e}")
        return

    # Move prospect card to 'booked' if matched
    if prospect:
        supabase.table("prospects").update({
            "status": "booked",
            "booked_at": "now()",
            "last_action_at": "now()",
            "calendly_event_id": event_id,
        }).eq("id", prospect["id"]).execute()

    # Send WhatsApp notifications
    from app.services.phase5_booking.twilio_notifier import send_booking_whatsapp
    await send_booking_whatsapp(invitee_name, scheduled_at, booking.get("id", ""), supabase)

    # Send confirmation email to prospect
    if invitee_email:
        await send_booking_confirmation_email(invitee_name, invitee_email, scheduled_at)

    logger.info(f"Booking processed for {invitee_name} — WhatsApp sent")


async def send_booking_confirmation_email(name: str, email: str, scheduled_at: str):
    """Send booking confirmation email to the prospect."""
    import sendgrid
    from sendgrid.helpers.mail import Mail

    try:
        sg = sendgrid.SendGridAPIClient(api_key=settings.sendgrid_api_key)

        body = f"""Hi {name},

Your strategy call is confirmed! Here are your details:

📅 Time: {scheduled_at}

We'll send you a calendar invite with the video link shortly.

Looking forward to speaking with you!

The Hypnotiic Team"""

        message = Mail(
            from_email=(settings.sendgrid_from_email, settings.sendgrid_from_name),
            to_emails=email,
            subject="Your call is confirmed! 🎉",
            plain_text_content=body,
        )
        sg.send(message)
        logger.info(f"Confirmation email sent to {email}")

    except Exception as e:
        logger.error(f"Confirmation email failed: {e}")
