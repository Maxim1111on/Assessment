"""
Phase 3 — Outreach Generation & Sending

Two channels only:
  1. Email  — auto-sends via Resend (free, 3000/month)
  2. Instagram DM — Claude writes the copy, stored as a one-click copy-paste on the card

No LinkedIn. No Phantombuster. No paid tools.
"""
import logging
import json
import anthropic
import resend
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

OUTREACH_PROMPT = """You are an expert copywriter specialising in cold outreach for coaches and consultants.

Write two highly personalised outreach messages for this prospect.
Use the audit insight as the opening hook — it must feel like you actually studied their content.

Prospect:
- Name: {name}
- Business: {business_name}
- Niche: {niche}
- Instagram: @{instagram_handle}
- Followers: {follower_count}

Audit insight (use this as the hook):
"{one_line_insight}"

Top weakness identified:
"{top_weakness}"

Our offer:
We help coaches and consultants get more booked calls through their content and online presence.
Book a free strategy call: {booking_link}

Return EXACT JSON with no extra text:
{{
  "email": {{
    "subject": "<compelling subject line, under 50 characters>",
    "body": "<3-4 short paragraphs, ends with the booking link naturally embedded, 150-200 words total>"
  }},
  "instagram_dm": {{
    "body": "<3-5 sentences, conversational, references their specific content, soft CTA at end, 60-80 words>"
  }}
}}

Rules:
- Reference the one_line_insight directly and specifically — never be generic
- Sound like a human, not a marketer
- No bullet points inside the messages"""


async def run_outreach_job():
    """Process all prospects in 'audited' status."""
    supabase = get_supabase_admin()
    prospects = (
        supabase.table("prospects")
        .select("*")
        .eq("status", "audited")
        .execute()
    )

    if not prospects.data:
        logger.info("No audited prospects ready for outreach")
        return

    for prospect in prospects.data:
        await send_outreach_for_prospect(prospect["id"])


async def send_outreach_for_prospect(
    prospect_id: str,
    channel: str = "all",
    custom_subject: str = None,
    custom_body: str = None,
):
    """Generate and send outreach for one prospect."""
    supabase = get_supabase_admin()

    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        logger.error(f"Prospect {prospect_id} not found")
        return
    p = prospect.data

    # Get the audit for this prospect
    audit = (
        supabase.table("audits")
        .select("*")
        .eq("prospect_id", prospect_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    audit_data = audit.data[0] if audit.data else {}

    # Generate copy with Claude (or use custom body if provided)
    if custom_body:
        messages = {channel: {"body": custom_body, "subject": custom_subject}}
    else:
        messages = await generate_outreach_copy(p, audit_data)

    if not messages:
        logger.error(f"Failed to generate outreach for {p['name']}")
        return

    # 1. Send email automatically via Resend
    if p.get("email") and "email" in messages:
        await send_email(p, messages["email"], supabase)

    # 2. Store Instagram DM copy for manual paste
    if p.get("instagram_handle") and "instagram_dm" in messages:
        supabase.table("outreach_messages").insert({
            "prospect_id": p["id"],
            "channel": "instagram_dm",
            "status": "pending",
            "body": messages["instagram_dm"]["body"],
        }).execute()
        logger.info(f"Instagram DM copy ready for @{p['instagram_handle']}")

    # Advance card to Contacted
    supabase.table("prospects").update({
        "status": "contacted",
        "contacted_at": "now()",
        "last_action_at": "now()",
    }).eq("id", prospect_id).execute()

    logger.info(f"Outreach done for {p['name']}")


async def generate_outreach_copy(prospect: dict, audit: dict) -> dict:
    """Ask Claude to write the outreach messages."""
    try:
        prompt = OUTREACH_PROMPT.format(
            name=prospect["name"],
            business_name=prospect.get("business_name") or "your business",
            niche=prospect.get("niche") or "coaching",
            instagram_handle=prospect.get("instagram_handle") or "",
            follower_count=prospect.get("follower_count") or 0,
            one_line_insight=audit.get("one_line_insight") or "your approach to content",
            top_weakness=audit.get("top_weakness") or "content consistency",
            booking_link=settings.booking_link,
        )

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )

        text = response.content[0].text
        # Extract the JSON block
        import re
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group())
    except Exception as e:
        logger.error(f"Claude outreach generation failed: {e}")
    return {}


async def send_email(prospect: dict, email_data: dict, supabase):
    """Send cold email via Resend."""
    resend.api_key = settings.resend_api_key
    try:
        response = resend.Emails.send({
            "from": settings.email_from,
            "to": [prospect["email"]],
            "subject": email_data.get("subject", "Quick thought on your content"),
            "text": email_data.get("body", ""),
        })

        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "sent",
            "subject": email_data.get("subject"),
            "body": email_data.get("body"),
            "sendgrid_message_id": response.get("id", ""),
        }).execute()

        logger.info(f"Email sent to {prospect['email']}")

    except Exception as e:
        logger.error(f"Email failed for {prospect['name']}: {e}")
        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "failed",
            "subject": email_data.get("subject"),
            "body": email_data.get("body"),
        }).execute()
