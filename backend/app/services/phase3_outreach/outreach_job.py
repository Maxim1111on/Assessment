"""
Phase 3 — Outreach Generation & Sending
Claude writes 3 versions of outreach. Email sends via SendGrid.
LinkedIn queues via Phantombuster. Instagram DM stored for manual paste.
"""
import logging
import json
import anthropic
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

OUTREACH_PROMPT = """You are an expert copywriter specialising in cold outreach for coaches and consultants.

Write three highly personalised outreach messages for this prospect. Use the audit insight as the opening hook — it must feel like you actually studied their content, not generic.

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
We help coaches and consultants get more booked calls through their social media presence. We identify exactly what's missing in their content and online presence, fix it, and handle the entire client acquisition system. Book a free strategy call: {calendly_link}

Write three versions. Return EXACT JSON:
{{
  "email": {{
    "subject": "<compelling email subject line>",
    "body": "<email body — 3-4 short paragraphs, ends with soft CTA to book a call, include the Calendly link naturally>"
  }},
  "instagram_dm": {{
    "body": "<Instagram DM — 3-5 sentences max, conversational tone, reference their content specifically, ends with question or soft CTA>"
  }},
  "linkedin": {{
    "body": "<LinkedIn message — professional but warm, 2-3 short paragraphs, mention the insight, invite to connect or book call>"
  }}
}}

Rules:
- Never use "I came across your profile" or "I noticed your content" — be MORE specific
- Name the specific thing you observed (reference the one_line_insight directly)
- Keep it human, not corporate
- No bullet points in the messages
- Email should be 150-200 words
- DM should be 60-80 words
- LinkedIn should be 100-130 words"""


async def run_outreach_job():
    """Run outreach for all prospects in 'audited' status."""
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
    channel: str = "email",
    custom_subject: str = None,
    custom_body: str = None,
):
    """Generate and send outreach for a single prospect."""
    supabase = get_supabase_admin()

    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        logger.error(f"Prospect {prospect_id} not found")
        return

    p = prospect.data

    # Fetch audit
    audit = (
        supabase.table("audits")
        .select("*")
        .eq("prospect_id", prospect_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    audit_data = audit.data[0] if audit.data else {}

    # Generate outreach copy
    if not custom_body:
        messages = await generate_outreach_messages(p, audit_data)
    else:
        messages = {channel: {"body": custom_body, "subject": custom_subject}}

    # Send email via SendGrid
    if "email" in messages and p.get("email"):
        await send_email_outreach(p, messages["email"], supabase)

    # Store Instagram DM for manual send
    if "instagram_dm" in messages:
        await store_instagram_dm(p, messages["instagram_dm"], supabase)

    # Queue LinkedIn via Phantombuster
    if "linkedin" in messages and p.get("linkedin_url"):
        await queue_linkedin_outreach(p, messages["linkedin"], supabase)

    # Advance to 'contacted'
    supabase.table("prospects").update({
        "status": "contacted",
        "contacted_at": "now()",
        "last_action_at": "now()",
    }).eq("id", prospect_id).execute()

    logger.info(f"Outreach complete for {p['name']}")


async def generate_outreach_messages(prospect: dict, audit: dict) -> dict:
    """Use Claude to generate personalised outreach messages."""
    prompt = OUTREACH_PROMPT.format(
        name=prospect["name"],
        business_name=prospect.get("business_name") or "your business",
        niche=prospect.get("niche") or "coaching",
        instagram_handle=prospect.get("instagram_handle") or "",
        follower_count=prospect.get("follower_count") or 0,
        one_line_insight=audit.get("one_line_insight") or "your unique coaching approach",
        top_weakness=audit.get("top_weakness") or "content strategy gaps",
        calendly_link=settings.calendly_link,
    )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )

    content = response.content[0].text
    from app.services.phase2_audit.audit_job import extract_json
    return extract_json(content)


async def send_email_outreach(prospect: dict, email_data: dict, supabase):
    """Send email via SendGrid and store in outreach_messages."""
    import sendgrid
    from sendgrid.helpers.mail import Mail

    sg = sendgrid.SendGridAPIClient(api_key=settings.sendgrid_api_key)

    message = Mail(
        from_email=(settings.sendgrid_from_email, settings.sendgrid_from_name),
        to_emails=prospect["email"],
        subject=email_data.get("subject", "Quick thought on your content"),
        plain_text_content=email_data.get("body", ""),
    )

    try:
        response = sg.send(message)
        sg_message_id = response.headers.get("X-Message-Id", "")

        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "sent",
            "subject": email_data.get("subject"),
            "body": email_data.get("body"),
            "sendgrid_message_id": sg_message_id,
        }).execute()

        logger.info(f"Email sent to {prospect['email']}")

    except Exception as e:
        logger.error(f"Email send failed for {prospect['id']}: {e}")
        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "failed",
            "subject": email_data.get("subject"),
            "body": email_data.get("body"),
        }).execute()


async def store_instagram_dm(prospect: dict, dm_data: dict, supabase):
    """Store Instagram DM copy (user pastes manually due to Meta API cold outreach limits)."""
    supabase.table("outreach_messages").insert({
        "prospect_id": prospect["id"],
        "channel": "instagram_dm",
        "status": "pending",
        "body": dm_data.get("body", ""),
    }).execute()
    logger.info(f"Instagram DM copy stored for @{prospect.get('instagram_handle')}")


async def queue_linkedin_outreach(prospect: dict, linkedin_data: dict, supabase):
    """Queue LinkedIn message via Phantombuster."""
    import httpx

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.phantombuster.com/api/v2/agents/launch",
                headers={"X-Phantombuster-Key": settings.phantombuster_api_key},
                json={
                    "id": settings.phantombuster_agent_id_max,
                    "argument": {
                        "profileUrl": prospect.get("linkedin_url"),
                        "message": linkedin_data.get("body"),
                    },
                },
            )

        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "linkedin",
            "status": "sent",
            "body": linkedin_data.get("body", ""),
        }).execute()

    except Exception as e:
        logger.error(f"Phantombuster queue failed for {prospect['id']}: {e}")
        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "linkedin",
            "status": "pending",
            "body": linkedin_data.get("body", ""),
        }).execute()
