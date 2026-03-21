"""
Phase 4 — Reply Detection & Response

When a prospect replies to email 1:
  - warm / hot  → generate their competitor analysis → send email 2 with the analysis + booking link
  - not_interested → archive the card gracefully

Claude Haiku classifies sentiment (cheapest model, ~$0.0001 per reply).
"""
import logging
import anthropic
import resend
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

SENTIMENT_PROMPT = """Classify this reply into ONE category:
- warm: curious, interested, asking questions, said yes to the offer
- hot: very enthusiastic, wants to book, ready to move forward
- not_interested: no thanks, unsubscribe, not relevant, negative

Reply: "{reply_text}"

Respond with ONLY one word."""

GRACEFUL_EXIT = """Write a 1-2 sentence gracious exit reply to someone who's not interested in our offer.

Their name: {name}

Rules: friendly, zero pressure, leave the door open if they change their mind.
Write only the message."""


async def handle_sendgrid_event(event: dict, message_id: str, event_type: str):
    """Handle an inbound event from Resend's webhook."""
    supabase = get_supabase_admin()

    outreach = (
        supabase.table("outreach_messages")
        .select("*, prospects(*)")
        .eq("sendgrid_message_id", message_id)
        .execute()
    )

    if not outreach.data:
        logger.warning(f"No message found for ID: {message_id}")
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
        reply_text = event.get("text", event.get("plain_text", ""))
        await handle_reply(message, prospect, reply_text, supabase)


async def handle_reply(message: dict, prospect: dict, reply_text: str, supabase):
    """Classify and respond to a reply."""
    if not reply_text or not prospect.get("id"):
        return

    sentiment = await classify_sentiment(reply_text)
    logger.info(f"Reply from {prospect.get('name')}: '{reply_text[:60]}...' → {sentiment}")

    # Record the reply on the message
    supabase.table("outreach_messages").update({
        "status": "replied",
        "reply_text": reply_text[:2000],
        "reply_sentiment": sentiment,
        "reply_received_at": "now()",
    }).eq("id", message["id"]).execute()

    if sentiment == "not_interested":
        # Archive and send a graceful exit
        supabase.table("prospects").update({
            "status": "archived",
            "last_action_at": "now()",
        }).eq("id", prospect["id"]).execute()

        await send_graceful_exit(prospect, message, supabase)
        return

    # warm or hot — move to Replied and send the competitor analysis
    supabase.table("prospects").update({
        "status": "replied",
        "replied_at": "now()",
        "last_action_at": "now()",
    }).eq("id", prospect["id"]).execute()

    await send_analysis_email(prospect, message, supabase)


async def classify_sentiment(reply_text: str) -> str:
    """Use Claude Haiku to classify the reply (cheapest model)."""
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


async def send_analysis_email(prospect: dict, original_message: dict, supabase):
    """
    Email 2 — generate the competitor analysis and send it.
    This is the actual value delivery — the lead magnet.
    """
    from app.services.phase3_outreach.competitor_analysis import generate_competitor_analysis
    from app.services.phase3_outreach.outreach_job import send_competitor_analysis_email

    try:
        # Generate the analysis (Apify scrape + Claude write-up)
        analysis_text = await generate_competitor_analysis(prospect["id"])

        if not analysis_text:
            # Fallback: just send the booking link if analysis fails
            analysis_text = (
                f"I ran the competitor analysis for your niche — "
                f"happy to walk you through the findings on a quick call.\n\n"
                f"You can grab 20 minutes here: {settings.booking_link}"
            )

        await send_competitor_analysis_email(prospect["id"], analysis_text)
        logger.info(f"Competitor analysis email sent to {prospect.get('name')}")

    except Exception as e:
        logger.error(f"Analysis email failed for {prospect.get('name')}: {e}")


async def send_graceful_exit(prospect: dict, original_message: dict, supabase):
    """Send a warm, no-pressure exit reply."""
    resend.api_key = settings.resend_api_key
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=100,
            messages=[{"role": "user", "content": GRACEFUL_EXIT.format(name=prospect.get("name", ""))}],
        )
        body = response.content[0].text.strip()
        subject = "Re: " + (original_message.get("subject") or "")

        send_response = resend.Emails.send({
            "from": settings.email_from,
            "to": [prospect.get("email")],
            "subject": subject,
            "text": body,
        })

        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "sent",
            "subject": subject,
            "body": body,
            "sequence_step": original_message.get("sequence_step", 1) + 1,
            "sendgrid_message_id": send_response.get("id", ""),
        }).execute()

    except Exception as e:
        logger.error(f"Graceful exit failed: {e}")
