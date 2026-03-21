"""
Phase 4 — SendGrid Reply Detection
Processes inbound email replies and classifies sentiment with Claude.
"""
import logging
import anthropic
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

SENTIMENT_PROMPT = """Classify this reply from a prospect into ONE of these categories:
- warm: Interested, asking questions, wants more info
- hot: Ready to book, asking for the link, very positive
- not_interested: No thanks, unsubscribe, not relevant

Reply text:
"{reply_text}"

Respond with ONLY one word: warm, hot, or not_interested"""

FOLLOWUP_PROMPT = """Write a short, natural follow-up message for this reply.

Original reply: "{reply_text}"
Sentiment: {sentiment}
Prospect name: {name}
Calendly link: {calendly_link}

Rules:
- If warm or hot: acknowledge their reply warmly, provide the Calendly link naturally, keep it under 80 words
- If not_interested: gracious exit, leave the door open, 1-2 sentences
- Sound human, not salesy

Write only the message, nothing else."""


async def handle_sendgrid_event(event: dict, sg_message_id: str, event_type: str):
    """Process a SendGrid event and update the corresponding outreach message."""
    supabase = get_supabase_admin()

    # Find the outreach message
    outreach = (
        supabase.table("outreach_messages")
        .select("*, prospects(*)")
        .eq("sendgrid_message_id", sg_message_id)
        .execute()
    )

    if not outreach.data:
        logger.warning(f"No outreach message found for SendGrid ID: {sg_message_id}")
        return

    message = outreach.data[0]
    prospect = message.get("prospects", {})

    if event_type == "open":
        supabase.table("outreach_messages").update({
            "status": "opened",
            "opened_at": "now()",
        }).eq("id", message["id"]).execute()

    elif event_type in ("delivered",):
        supabase.table("outreach_messages").update({
            "status": "delivered",
        }).eq("id", message["id"]).execute()

    elif event_type == "bounce":
        supabase.table("outreach_messages").update({"status": "bounced"}).eq("id", message["id"]).execute()

    elif event_type in ("inbound_parse", "reply"):
        # Handle reply
        reply_text = event.get("text", event.get("html", ""))
        await handle_reply(message, prospect, reply_text, supabase)


async def handle_reply(message: dict, prospect: dict, reply_text: str, supabase):
    """Classify reply sentiment and trigger appropriate follow-up."""
    if not reply_text:
        return

    # Classify with Claude
    sentiment = await classify_sentiment(reply_text)
    logger.info(f"Reply sentiment for {prospect.get('name', '')}: {sentiment}")

    # Update outreach message
    supabase.table("outreach_messages").update({
        "status": "replied",
        "reply_text": reply_text[:2000],
        "reply_sentiment": sentiment,
        "reply_received_at": "now()",
    }).eq("id", message["id"]).execute()

    # Advance prospect to 'replied'
    supabase.table("prospects").update({
        "status": "replied",
        "replied_at": "now()",
        "last_action_at": "now()",
    }).eq("id", prospect["id"]).execute()

    # Archive if not interested
    if sentiment == "not_interested":
        supabase.table("prospects").update({"status": "archived"}).eq("id", prospect["id"]).execute()
        return

    # Send follow-up for warm/hot
    await send_followup(message, prospect, reply_text, sentiment, supabase)


async def classify_sentiment(reply_text: str) -> str:
    """Use Claude to classify reply sentiment."""
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=10,
            messages=[{
                "role": "user",
                "content": SENTIMENT_PROMPT.format(reply_text=reply_text[:500]),
            }],
        )
        sentiment = response.content[0].text.strip().lower()
        return sentiment if sentiment in ("warm", "hot", "not_interested") else "warm"
    except Exception as e:
        logger.error(f"Sentiment classification failed: {e}")
        return "warm"


async def send_followup(message: dict, prospect: dict, reply_text: str, sentiment: str, supabase):
    """Generate and send a follow-up email."""
    import sendgrid
    from sendgrid.helpers.mail import Mail

    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=300,
            messages=[{
                "role": "user",
                "content": FOLLOWUP_PROMPT.format(
                    reply_text=reply_text[:500],
                    sentiment=sentiment,
                    name=prospect.get("name", ""),
                    calendly_link=settings.calendly_link,
                ),
            }],
        )
        followup_body = response.content[0].text.strip()

        # Send via SendGrid
        sg = sendgrid.SendGridAPIClient(api_key=settings.sendgrid_api_key)
        mail = Mail(
            from_email=(settings.sendgrid_from_email, settings.sendgrid_from_name),
            to_emails=prospect.get("email"),
            subject="Re: " + (message.get("subject") or "Following up"),
            plain_text_content=followup_body,
        )
        sg_response = sg.send(mail)

        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "sent",
            "subject": "Re: " + (message.get("subject") or "Following up"),
            "body": followup_body,
            "sequence_step": (message.get("sequence_step", 1) + 1),
            "sendgrid_message_id": sg_response.headers.get("X-Message-Id", ""),
        }).execute()

    except Exception as e:
        logger.error(f"Follow-up send failed: {e}")
