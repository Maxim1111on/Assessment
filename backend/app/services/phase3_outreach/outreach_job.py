"""
Phase 3 — Outreach Generation & Sending

Strategy:
  Email 1 — No links. Hook from content audit. Offer free competitor analysis. CTA = reply.
  Email 2 — After reply: send the actual competitor analysis + booking link.
  Email 3 — If no reply in 4 days: short follow-up, then stop.

Instagram DM — Stored as copy-paste, same hook approach, no link.
"""
import logging
import json
import re
import anthropic
import resend
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ─── Email 1: No links. Offer the competitor analysis. Goal = get a reply. ───
EMAIL_1_PROMPT = """You are writing a cold outreach email on behalf of a social media growth agency.

The goal of this email is ONE thing: get a reply. Not to sell. Not to book a call.
We are offering to send them a free competitor analysis of their top 10 competitors.

This email must have:
- NO links (not even the booking link)
- NO calls to action like "book a call" or "schedule a chat"
- A very specific, researched-sounding opening line based on the audit insight
- A natural offer of the competitor analysis
- A simple question at the end that's easy to say yes to

Prospect:
- Name: {name}
- Business: {business_name}
- Niche: {niche}
- Instagram: @{instagram_handle}
- Followers: {follower_count}

Audit insight (use this as the very first line — make it feel like you actually watched their content):
"{one_line_insight}"

Top weakness we spotted:
"{top_weakness}"

Our lead magnet: a free competitor analysis — we identify their top 10 direct competitors,
show exactly what content is working for them, what gaps exist, and where the prospect
is leaving attention on the table.

Return EXACT JSON, no extra text:
{{
  "subject": "<subject line — curious, not salesy, under 45 characters, no exclamation marks>",
  "body": "<the email — 3 short paragraphs max, ends with a simple yes/no question like 'Want me to send it over?', 120-150 words, NO links anywhere>"
}}

The opening line must reference the one_line_insight directly and specifically.
Sound like a real person who spent 10 minutes on their Instagram, not a template."""

# ─── Instagram DM 1: Same approach — no link, offer the analysis ─────────────
DM_1_PROMPT = """Write a cold Instagram DM offering a free competitor analysis.

Prospect: {name} (@{instagram_handle}), {niche}, {follower_count} followers
Audit insight: "{one_line_insight}"

Rules:
- 3-4 sentences MAX
- Open with the specific insight — make it clear you looked at their actual content
- Offer the free competitor analysis naturally
- End with a simple question (not "book a call")
- NO links, NO emojis, NO hashtags
- Sound human, like a DM from someone who genuinely noticed something

Return EXACT JSON:
{{"body": "<the DM>"}}"""

# ─── Email 3: Follow-up if no reply after 4 days ────────────────────────────
EMAIL_3_PROMPT = """Write a short follow-up email to someone who didn't reply to our first email.

We previously offered them a free competitor analysis of their top 10 Instagram competitors.
Original subject: "{original_subject}"
Prospect name: {name}

Rules:
- 2-3 sentences only
- Reference what we offered (the competitor analysis)
- Light, no pressure
- NO links
- End with the same simple question

Return EXACT JSON:
{{"subject": "Re: {original_subject}", "body": "<the follow-up>"}}"""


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
    """Generate and send initial outreach for one prospect."""
    supabase = get_supabase_admin()

    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        return
    p = prospect.data

    audit = (
        supabase.table("audits")
        .select("*")
        .eq("prospect_id", prospect_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    audit_data = audit.data[0] if audit.data else {}

    if custom_body:
        messages = {channel: {"body": custom_body, "subject": custom_subject}}
    else:
        messages = await generate_email_1_and_dm(p, audit_data)

    if not messages:
        logger.error(f"Failed to generate outreach for {p['name']}")
        return

    # Send email 1 (no links)
    if p.get("email") and "email" in messages:
        await send_email(p, messages["email"], supabase, sequence_step=1)

    # Store Instagram DM copy
    if p.get("instagram_handle") and "instagram_dm" in messages:
        supabase.table("outreach_messages").insert({
            "prospect_id": p["id"],
            "channel": "instagram_dm",
            "status": "pending",
            "body": messages["instagram_dm"]["body"],
            "sequence_step": 1,
        }).execute()

    supabase.table("prospects").update({
        "status": "contacted",
        "contacted_at": "now()",
        "last_action_at": "now()",
    }).eq("id", prospect_id).execute()

    logger.info(f"Email 1 + DM copy done for {p['name']}")


async def send_followup_email_3(prospect_id: str):
    """Send a light follow-up (email 3) if no reply after 4 days."""
    supabase = get_supabase_admin()

    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        return
    p = prospect.data

    # Only send if still in 'contacted' (no reply yet)
    if p["status"] != "contacted":
        return

    # Get original email for subject line context
    original = (
        supabase.table("outreach_messages")
        .select("subject")
        .eq("prospect_id", prospect_id)
        .eq("channel", "email")
        .eq("sequence_step", 1)
        .execute()
    )
    original_subject = original.data[0]["subject"] if original.data else "your competitor analysis"

    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            messages=[{"role": "user", "content": EMAIL_3_PROMPT.format(
                name=p["name"],
                original_subject=original_subject,
            )}],
        )
        data = _extract_json(response.content[0].text)
        if data:
            await send_email(p, data, supabase, sequence_step=3)
            logger.info(f"Follow-up email 3 sent to {p['name']}")
    except Exception as e:
        logger.error(f"Email 3 failed for {p['name']}: {e}")


async def send_competitor_analysis_email(prospect_id: str, analysis_text: str):
    """
    Email 2 — sends after the prospect replies 'yes'.
    Contains the actual competitor analysis + booking link at the end.
    Called from the reply handler when sentiment is warm/hot.
    """
    supabase = get_supabase_admin()

    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data or not prospect.data.get("email"):
        return
    p = prospect.data

    original = (
        supabase.table("outreach_messages")
        .select("subject")
        .eq("prospect_id", prospect_id)
        .eq("channel", "email")
        .eq("sequence_step", 1)
        .execute()
    )
    original_subject = original.data[0]["subject"] if original.data else "your competitor analysis"

    body = f"""Hi {p['name']},

Here's the competitor breakdown I mentioned — your top 10 direct competitors on Instagram:

{analysis_text}

The biggest gap I see for you is in the last section. That's the exact area where most coaches in your niche are leaving bookings on the table.

If you want to talk through what this means specifically for your content and how to close that gap, I have a free 20-minute strategy call available here: {settings.booking_link}

No pitch — just a look at what's working in your niche and what to do about it.

Let me know,
The Hypnotiic Team"""

    email_data = {
        "subject": f"Re: {original_subject}",
        "body": body,
    }
    await send_email(p, email_data, supabase, sequence_step=2)
    logger.info(f"Competitor analysis email 2 sent to {p['name']}")


async def generate_email_1_and_dm(prospect: dict, audit: dict) -> dict:
    """Generate email 1 and Instagram DM using Claude."""
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

        # Email 1
        email_response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=800,
            messages=[{"role": "user", "content": EMAIL_1_PROMPT.format(
                name=prospect["name"],
                business_name=prospect.get("business_name") or "your business",
                niche=prospect.get("niche") or "coaching",
                instagram_handle=prospect.get("instagram_handle") or "",
                follower_count=prospect.get("follower_count") or 0,
                one_line_insight=audit.get("one_line_insight") or "your content stands out in your niche",
                top_weakness=audit.get("top_weakness") or "content consistency",
            )}],
        )
        email_data = _extract_json(email_response.content[0].text)

        # Instagram DM
        dm_response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            messages=[{"role": "user", "content": DM_1_PROMPT.format(
                name=prospect["name"],
                instagram_handle=prospect.get("instagram_handle") or "",
                niche=prospect.get("niche") or "coaching",
                follower_count=prospect.get("follower_count") or 0,
                one_line_insight=audit.get("one_line_insight") or "your content approach",
            )}],
        )
        dm_data = _extract_json(dm_response.content[0].text)

        return {
            "email": email_data,
            "instagram_dm": dm_data or {},
        }

    except Exception as e:
        logger.error(f"Claude generation failed: {e}")
        return {}


async def send_email(prospect: dict, email_data: dict, supabase, sequence_step: int = 1):
    """Send via Resend and record in outreach_messages."""
    resend.api_key = settings.resend_api_key
    try:
        response = resend.Emails.send({
            "from": settings.email_from,
            "to": [prospect["email"]],
            "subject": email_data.get("subject", "Quick question"),
            "text": email_data.get("body", ""),
        })
        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "sent",
            "subject": email_data.get("subject"),
            "body": email_data.get("body"),
            "sequence_step": sequence_step,
            "sendgrid_message_id": response.get("id", ""),
        }).execute()
        logger.info(f"Email (step {sequence_step}) sent to {prospect['email']}")
    except Exception as e:
        logger.error(f"Email failed for {prospect['name']}: {e}")
        supabase.table("outreach_messages").insert({
            "prospect_id": prospect["id"],
            "channel": "email",
            "status": "failed",
            "subject": email_data.get("subject"),
            "body": email_data.get("body"),
            "sequence_step": sequence_step,
        }).execute()


def _extract_json(text: str) -> dict:
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return {}
