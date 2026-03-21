"""
Phase 2 — Content Audit
Runs on all Identified cards.
Claude Sonnet analyses the prospect's last 12 posts and generates an audit.
"""
import logging
import json
import anthropic
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

AUDIT_PROMPT = """You are an expert social media content strategist. Analyse the following Instagram profile data for a coach or consultant.

Profile:
- Name: {name}
- Business: {business_name}
- Niche: {niche}
- Followers: {follower_count}
- Average engagement rate: {engagement_rate}%
- Posts per week: {posts_per_week}

Recent posts data:
{posts_data}

Provide a detailed content audit with the following EXACT JSON structure:
{{
  "hook_quality_score": <integer 0-10>,
  "overall_score": <integer 0-100>,
  "engagement_pattern": "<2-3 sentence summary of engagement patterns>",
  "content_type_breakdown": {{
    "educational": "<percentage>%",
    "personal_story": "<percentage>%",
    "promotional": "<percentage>%",
    "entertainment": "<percentage>%",
    "other": "<percentage>%"
  }},
  "top_weakness": "<single most impactful weakness to fix>",
  "one_line_insight": "<highly specific, personalised observation about their content that shows you've done your research — this becomes the opening hook of the outreach message>",
  "full_audit": "<3-4 paragraph detailed analysis covering hook quality, content strategy, audience engagement, and growth opportunities>"
}}

The one_line_insight must be SPECIFIC to this person — reference their actual content, posting style, or a pattern you noticed. Never be generic. This is what will make the outreach feel human and researched."""


async def run_audit_job():
    """Run audit for all prospects in 'identified' status."""
    supabase = get_supabase_admin()
    prospects = (
        supabase.table("prospects")
        .select("*")
        .eq("status", "identified")
        .execute()
    )

    if not prospects.data:
        logger.info("No identified prospects to audit")
        return

    for prospect in prospects.data:
        await run_audit_for_prospect(prospect["id"])


async def run_audit_for_prospect(prospect_id: str):
    """Run Claude audit for a single prospect."""
    supabase = get_supabase_admin()

    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        logger.error(f"Prospect {prospect_id} not found")
        return

    p = prospect.data
    logger.info(f"Running audit for {p['name']} (@{p.get('instagram_handle', 'N/A')})")

    # Fetch recent posts via Apify if we have an Instagram handle
    posts_data = await fetch_recent_posts(p.get("instagram_handle", ""))

    prompt = AUDIT_PROMPT.format(
        name=p["name"],
        business_name=p.get("business_name") or "Unknown",
        niche=p.get("niche") or "Coaching",
        follower_count=p.get("follower_count") or 0,
        engagement_rate=p.get("avg_engagement_rate") or 0,
        posts_per_week=p.get("posts_per_week") or 0,
        posts_data=json.dumps(posts_data, indent=2) if posts_data else "No post data available",
    )

    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}],
        )

        content = response.content[0].text
        # Extract JSON from response
        audit_data = extract_json(content)

        # Save audit to DB
        audit_record = {
            "prospect_id": prospect_id,
            "hook_quality_score": audit_data.get("hook_quality_score"),
            "overall_score": audit_data.get("overall_score"),
            "engagement_pattern": audit_data.get("engagement_pattern"),
            "content_type_breakdown": audit_data.get("content_type_breakdown"),
            "top_weakness": audit_data.get("top_weakness"),
            "one_line_insight": audit_data.get("one_line_insight"),
            "full_audit_text": audit_data.get("full_audit"),
            "posts_analyzed": len(posts_data),
            "raw_posts_data": posts_data,
        }

        supabase.table("audits").insert(audit_record).execute()

        # Advance card to 'audited'
        supabase.table("prospects").update({
            "status": "audited",
            "last_action_at": "now()",
        }).eq("id", prospect_id).execute()

        logger.info(f"Audit complete for {p['name']} — score: {audit_data.get('overall_score')}")

    except Exception as e:
        logger.error(f"Audit failed for {prospect_id}: {e}")


async def fetch_recent_posts(instagram_handle: str) -> list:
    """Fetch recent 12 posts for a profile via Apify."""
    if not instagram_handle or not settings.apify_api_key:
        return []

    try:
        from apify_client import ApifyClient
        client = ApifyClient(settings.apify_api_key)

        run_input = {
            "usernames": [instagram_handle],
            "resultsLimit": 12,
        }
        run = client.actor("apify/instagram-post-scraper").call(run_input=run_input)
        posts = list(client.dataset(run["defaultDatasetId"]).iterate_items())

        return [{
            "caption": p.get("caption", "")[:500],
            "likes": p.get("likesCount", 0),
            "comments": p.get("commentsCount", 0),
            "timestamp": p.get("timestamp", ""),
            "type": p.get("type", "image"),
        } for p in posts[:12]]

    except Exception as e:
        logger.error(f"Failed to fetch posts for @{instagram_handle}: {e}")
        return []


def extract_json(text: str) -> dict:
    """Extract JSON object from Claude's response text."""
    import re
    # Try to find JSON block
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return {}
