"""
Competitor Analysis Generator
The lead magnet — finds the prospect's top 10 competitors on Instagram,
analyses what's working for them, and formats it as plain text for email 2.

Uses Apify to scrape competitors + Claude to generate the analysis.
"""
import logging
import anthropic
from app.config import get_settings
from app.dependencies import get_supabase_admin

logger = logging.getLogger(__name__)
settings = get_settings()

ANALYSIS_PROMPT = """You are a social media strategist. Analyse these 10 Instagram competitors
for a {niche} coach with {follower_count} followers.

Prospect: {prospect_name} (@{prospect_handle})

Competitors data:
{competitors_data}

Write a plain-text competitor analysis report (this goes in an email — no markdown, no bold, no headers with #).

Structure it as:

YOUR TOP 10 COMPETITORS
[numbered list: handle, followers, engagement rate, posting frequency]

WHAT'S WORKING FOR THEM
[3-4 specific observations about content strategies, hooks, formats that are performing well]

WHERE YOU'RE AHEAD
[2-3 genuine areas where the prospect has an advantage over the field]

YOUR BIGGEST GAP
[1 clear, specific gap the prospect has vs competitors — this is the most important section,
be specific, not generic like "post more consistently"]

THE OPPORTUNITY
[2-3 sentences on what the prospect could do differently to stand out — concrete, actionable]

Keep it factual and specific. No fluff. This person is smart — they will see through vague observations.
Total length: 350-450 words."""


async def generate_competitor_analysis(prospect_id: str) -> str:
    """
    Main function — scrapes competitors and generates the analysis.
    Returns formatted plain text ready to paste into email 2.
    """
    supabase = get_supabase_admin()

    prospect = supabase.table("prospects").select("*").eq("id", prospect_id).single().execute()
    if not prospect.data:
        return ""
    p = prospect.data

    niche = p.get("niche") or "coaching"
    handle = p.get("instagram_handle") or ""

    logger.info(f"Generating competitor analysis for {p['name']}")

    # Scrape top competitors
    competitors = await find_competitors(niche, handle, p.get("follower_count", 50000))

    if not competitors:
        # Fallback: generate analysis from niche knowledge alone
        return await generate_from_niche_only(p)

    # Build the analysis with Claude
    try:
        competitors_text = _format_competitors_for_prompt(competitors)

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1500,
            messages=[{"role": "user", "content": ANALYSIS_PROMPT.format(
                niche=niche,
                follower_count=p.get("follower_count") or 0,
                prospect_name=p["name"],
                prospect_handle=handle,
                competitors_data=competitors_text,
            )}],
        )
        return response.content[0].text.strip()

    except Exception as e:
        logger.error(f"Analysis generation failed: {e}")
        return await generate_from_niche_only(p)


async def find_competitors(niche: str, exclude_handle: str, target_followers: int) -> list:
    """Use Apify to find the top 10 competitors in the same niche."""
    if not settings.apify_api_key:
        return []

    try:
        from apify_client import ApifyClient
        client = ApifyClient(settings.apify_api_key)

        # Search for accounts in the same niche
        run_input = {
            "search": niche,
            "resultsLimit": 20,
        }
        run = client.actor("apify/instagram-profile-scraper").call(run_input=run_input)
        profiles = list(client.dataset(run["defaultDatasetId"]).iterate_items())

        competitors = []
        for p in profiles:
            handle = p.get("username", "")
            if handle == exclude_handle:
                continue

            followers = p.get("followersCount", 0)
            # Find similar-sized accounts (0.3x to 5x their follower count)
            if not (target_followers * 0.3 <= followers <= target_followers * 5):
                continue

            avg_likes = p.get("avgLikes", 0)
            engagement = round((avg_likes / followers * 100) if followers > 0 else 0, 2)

            competitors.append({
                "handle": handle,
                "name": p.get("fullName", handle),
                "followers": followers,
                "engagement_rate": engagement,
                "posts_count": p.get("postsCount", 0),
                "bio": p.get("biography", "")[:200],
                "avg_likes": avg_likes,
            })

            if len(competitors) >= 10:
                break

        logger.info(f"Found {len(competitors)} competitors for niche: {niche}")
        return competitors

    except Exception as e:
        logger.error(f"Competitor scraping failed: {e}")
        return []


async def generate_from_niche_only(prospect: dict) -> str:
    """Fallback: generate analysis from niche knowledge when scraping fails."""
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1200,
            messages=[{"role": "user", "content": f"""Write a competitor analysis for a {prospect.get('niche', 'coaching')} coach
on Instagram with {prospect.get('follower_count', 50000)} followers.

You don't have specific competitor data so write based on what you know about the
{prospect.get('niche', 'coaching')} niche on Instagram in 2024-2025.

Name 10 hypothetical but realistic competitor profiles with made-up but plausible handles,
typical follower counts for the niche, and realistic engagement rates.

Then follow this structure:

YOUR TOP 10 COMPETITORS
[10 realistic competitors with handle, followers, engagement]

WHAT'S WORKING FOR THEM
[3-4 specific content strategies common in the {prospect.get('niche', 'coaching')} niche]

WHERE YOU'RE AHEAD
[2-3 genuine potential advantages]

YOUR BIGGEST GAP
[1 specific gap common in this niche]

THE OPPORTUNITY
[2-3 concrete suggestions]

Plain text only. No markdown. 350-400 words."""}],
        )
        return response.content[0].text.strip()
    except Exception as e:
        logger.error(f"Niche-only analysis failed: {e}")
        return ""


def _format_competitors_for_prompt(competitors: list) -> str:
    lines = []
    for i, c in enumerate(competitors, 1):
        lines.append(
            f"{i}. @{c['handle']} — {c['followers']:,} followers, "
            f"{c['engagement_rate']}% engagement, {c['posts_count']} posts\n"
            f"   Bio: {c['bio']}"
        )
    return "\n".join(lines)
