"""
Phase 1 — Prospect Discovery
Runs nightly via APScheduler.
Uses Apify to scrape Instagram/LinkedIn for coaches & consultants matching ICP.
"""
import logging
from typing import Any
from app.dependencies import get_supabase_admin
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ICP filters
ICP_FILTERS = {
    "max": {
        "gender": "male",
        "niches": ["business coach", "consultant", "life coach", "mindset coach", "sales coach"],
        "min_followers": 5000,
        "max_followers": 500000,
        "min_engagement_rate": 0.5,
        "max_engagement_rate": 5.0,
        "min_posts_per_week": 3,
    },
    "kathya": {
        "gender": "female",
        "niches": ["business coach", "consultant", "life coach", "wellness coach", "mindset coach"],
        "min_followers": 5000,
        "max_followers": 500000,
        "min_engagement_rate": 0.5,
        "max_engagement_rate": 5.0,
        "min_posts_per_week": 3,
    },
}


async def run_discovery_job():
    """Main nightly discovery job — runs for both boards."""
    logger.info("Starting prospect discovery job")
    for board_owner in ["max", "kathya"]:
        await discover_for_board(board_owner)
    logger.info("Discovery job complete")


async def discover_for_board(board_owner: str):
    """Run Apify scraper for a specific board's ICP."""
    from apify_client import ApifyClient

    client = ApifyClient(settings.apify_api_key)
    icp = ICP_FILTERS[board_owner]

    for niche in icp["niches"]:
        try:
            run_input = {
                "search": f"{niche}",
                "resultsLimit": 50,
                "minFollowerCount": icp["min_followers"],
                "maxFollowerCount": icp["max_followers"],
            }

            run = client.actor("apify/instagram-profile-scraper").call(run_input=run_input)
            dataset = client.dataset(run["defaultDatasetId"]).iterate_items()

            saved_count = 0
            for item in dataset:
                if await should_qualify_prospect(item, icp):
                    await save_prospect(item, board_owner, niche)
                    saved_count += 1

            logger.info(f"Discovered {saved_count} prospects for {board_owner} / {niche}")

        except Exception as e:
            logger.error(f"Discovery error for {board_owner}/{niche}: {e}")


async def should_qualify_prospect(item: dict, icp: dict) -> bool:
    """Check if a scraped profile meets ICP criteria."""
    followers = item.get("followersCount", 0)
    posts = item.get("postsCount", 0)
    if not (icp["min_followers"] <= followers <= icp["max_followers"]):
        return False

    # Basic engagement calculation
    avg_likes = item.get("avgLikes", 0)
    if followers > 0:
        engagement = (avg_likes / followers) * 100
        if not (icp["min_engagement_rate"] <= engagement <= icp["max_engagement_rate"]):
            return False

    return True


async def save_prospect(item: dict, board_owner: str, niche: str):
    """Save a discovered prospect to Supabase if not already exists."""
    supabase = get_supabase_admin()
    handle = item.get("username", "")

    # Check for duplicates
    existing = (
        supabase.table("prospects")
        .select("id")
        .eq("instagram_handle", handle)
        .execute()
    )
    if existing.data:
        return  # Already in system

    followers = item.get("followersCount", 0)
    avg_likes = item.get("avgLikes", 0)
    engagement = round((avg_likes / followers * 100) if followers > 0 else 0, 2)

    prospect_data = {
        "board_owner": board_owner,
        "status": "identified",
        "position": 0,
        "name": item.get("fullName") or handle,
        "business_name": item.get("businessCategoryName"),
        "niche": niche,
        "instagram_handle": handle,
        "instagram_url": f"https://instagram.com/{handle}",
        "website_url": item.get("externalUrl"),
        "follower_count": followers,
        "avg_engagement_rate": engagement,
        "source": "apify",
    }

    supabase.table("prospects").insert(prospect_data).execute()
    logger.info(f"Saved new prospect: @{handle} for {board_owner}")


async def process_phantombuster_export(payload: dict):
    """Process Phantombuster webhook completion and import prospects."""
    logger.info(f"Processing Phantombuster export: {payload.get('id', '')}")
    # Phantombuster sends a webhook with the agent ID and result URL
    # Download the CSV/JSON results and process them
    agent_id = payload.get("id", "")

    # Determine board owner from agent ID
    board_owner = None
    if agent_id == settings.phantombuster_agent_id_max:
        board_owner = "max"
    elif agent_id == settings.phantombuster_agent_id_kathya:
        board_owner = "kathya"

    if not board_owner:
        logger.warning(f"Unknown Phantombuster agent ID: {agent_id}")
        return

    # Results are in payload
    results = payload.get("output", [])
    saved = 0
    for item in results:
        await save_prospect(item, board_owner, "consultant")
        saved += 1

    logger.info(f"Imported {saved} prospects from Phantombuster for {board_owner}")
