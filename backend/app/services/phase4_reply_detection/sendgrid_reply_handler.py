"""
Phase 4 — Email Reply Detection
Resend forwards inbound replies to this webhook.
Claude classifies the sentiment, then auto-sends a follow-up with the booking link.
"""
import logging
import anthropic
import resend
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

SENTIMENT_PROMPT = """Classify this reply from a prospect into ONE of these three categories:
- warm: Interested, asking questions, open to learning more
- hot: Ready to book, asking for the link, very positive response
- not_interested: No thanks, unsubscribe, wrong fit, or negative

Reply:
"{reply_text}"

Respond with ONLY one word: warm, hot, or not_interested"""

FOLLOWUP_PROMPT = """Write a short, natural follow-up reply to this prospect.

Their reply: "{reply_text}"
Sentiment: {sentiment}
Their name: {name}
Booking link: {booking_link}

Rules:
- warm or hot: acknowledge warmly, drop the booking link naturally, under 80 words
- not_interested: friendly exit, leave door open, 1-2 sentences only
- Sound like a real person replying, not a template

Write only the message text, nothing else."""


async def handle_sendgrid_event(event: dict, message_id: str, event_type: str):
    """Handle an inbound event from Resend's webhook."""
    supabase = get_supabase_admin()

    # Look up which outreach message this belongs to
    outreach = (
        supabase.table("outreach_messages")
        .select("*, prospects(*)")
        .eq("sendgrid_message_id", message_id)
        .execute()
    )

    if not outreach.data:
        logger.warning(f"No outreach message found for ID: {message_id}")
        return

    message = outreach.data[0]
    prospect = message.get("prospects", {})

    if event_type == "email.opened":
        supabase.table("outreach_messages").update({
            "status": "opened",
            "opened_at": "now()",
        }).eq("id", message["id"]).execute()

    elif event_type == "email.delivered":
        supabase.table("outreach_messages").update({"status": "delivered"}).eq("id", message["id"]).execute()

    elif event_type == "email.bounced":
        supabase.table("outreach_messages").update({"status": "bounced"}).eq("id", message["id"]).execute()

    elif event_type in ("email.replied", "inbound_parse"):
        reply_text = event.get("text", event.get("plain_text", event.get("html", "")))
        await handle_reply(message, prospect, reply_text, supabase)


async def handle_reply(message: dict, prospect: dict, reply_text: str, supabase):
    """Classify the reply and send the right follow-up."""
    if not reply_text or not prospect.get("id"):
        return

    sentiment = await classify_sentiment(reply_text)
    logger.info(f"Reply from {prospect.get('name')}: {sentiment}")

    # Record the reply
    supabase.table("outreach_messages").update({
        "status": "replied",
        "reply_text": reply_text[:2000],
        "reply_sentiment": sentiment,
        "reply_received_at": "now()",
    }).eq("id", message["id"]).execute()

    # Move card to Replied (or Archived if not interested)
    new_status = "archived" if sentiment == "not_interested" else "replied"
    supabase.table("prospects").update({
        "status": new_status,
        "replied_at": "now()",
        "last_action_at": "now()",
    }).eq("id", prospect["id"]).execute()

    if sentiment == "not_interested":
        return

    # Send follow-up for warm/hot replies
    await send_followup(message, prospect, reply_text, sentiment, supabase)


async def classify_sentiment(reply_text: str) -> str:
    """Use Claude Haiku (cheapest model) to classify the reply."""
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=10,
            messages=[{"role": "user", "content": SENTIMENT_PROMPT.format(reply_text=reply_text[:500])}],
        )
        sentiment = response.content[0].text.strip().lower()
        return sentiment if sentiment in ("warm", "hot", "not_interested") else "warm"
    except Exception as e:
        logger.error(f"Sentiment classification failed: {e}")
        return "warm"


async def send_followup(message: dict, prospect: dict, reply_text: str, sentiment: str, supabase):
    """Write and send a follow-up email via Resend."""
    resend.api_key = settings.resend_api_key
    try:
        # Write the follow-up with Claude
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=300,
            messages=[{"role": "user", "content": FOLLOWUP_PROMPT.format(
                reply_text=reply_text[:500],
                sentiment=sentiment,
                name=prospect.get("name", ""),
                booking_link=settings.booking_link,
            )}],
        )
        followup_body = response.content[0].text.strip()

        subject = "Re: " + (message.get("subject") or "Following up")
        send_response = resend.Emails.send({
            "from": settings.email_from,
            "to": [prospect.get("email")],
            "subject": subject,
            "text": followup_body,
        })

        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "sent",
            "subject": subject,
            "body": followup_body,
            "sequence_step": message.get("sequence_step", 1) + 1,
            "sendgrid_message_id": send_response.get("id", ""),
        }).execute()

        logger.info(f"Follow-up sent to {prospect.get('name')}")

    except Exception as e:
        logger.error(f"Follow-up failed for {prospect.get('name')}: {e}")
