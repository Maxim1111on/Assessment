"""
Phase 5 — Twilio WhatsApp Notifications
Fires when a card moves to Booked.
Notifies Max and Kathya via WhatsApp.
"""
import logging
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def send_booking_whatsapp(
    invitee_name: str,
    scheduled_at: str,
    booking_id: str,
    supabase=None,
):
    """Send WhatsApp notification to Max and Kathya about a new booking."""
    from twilio.rest import Client

    message = (
        f"🎉 *New Booking Alert!*\n\n"
        f"*Prospect:* {invitee_name}\n"
        f"*Call Time:* {scheduled_at}\n\n"
        f"View in CRM: {settings.frontend_url}/booking/{booking_id}"
    )

    client = Client(settings.twilio_account_sid, settings.twilio_auth_token)

    recipients = []
    if settings.twilio_max_whatsapp:
        recipients.append(settings.twilio_max_whatsapp)
    if settings.twilio_kathya_whatsapp:
        recipients.append(settings.twilio_kathya_whatsapp)

    for recipient in recipients:
        try:
            client.messages.create(
                body=message,
                from_=settings.twilio_whatsapp_from,
                to=recipient,
            )
            logger.info(f"WhatsApp notification sent to {recipient}")
        except Exception as e:
            logger.error(f"WhatsApp send failed to {recipient}: {e}")

    # Update booking record
    if supabase and booking_id:
        try:
            supabase.table("bookings").update({
                "whatsapp_notification_sent": True,
            }).eq("id", booking_id).execute()
        except Exception as e:
            logger.error(f"Failed to update booking notification status: {e}")
