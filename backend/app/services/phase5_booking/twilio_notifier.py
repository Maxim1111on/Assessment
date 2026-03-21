"""
Daily Digest Email
Sends Max and Kathya a summary of today's pipeline activity each evening.
Free — uses Resend.
"""
import logging
import resend
from datetime import datetime, timezone, timedelta
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def send_daily_digest():
    """Build and send the daily pipeline digest to Max and Kathya."""
    from app.dependencies import get_supabase_admin
    supabase = get_supabase_admin()

    today_start = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()

    # Gather today's stats
    new_prospects = supabase.table("prospects").select("id", count="exact").gte("created_at", today_start).execute()
    audited = supabase.table("prospects").select("id", count="exact").eq("status", "audited").gte("last_action_at", today_start).execute()
    contacted = supabase.table("prospects").select("id", count="exact").eq("status", "contacted").gte("contacted_at", today_start).execute()
    replied = supabase.table("prospects").select("id", count="exact").eq("status", "replied").gte("replied_at", today_start).execute()
    booked = supabase.table("prospects").select("id", count="exact").eq("status", "booked").gte("booked_at", today_start).execute()

    # Pipeline totals (all time)
    pipeline = supabase.table("prospects").select("status, board_owner").neq("status", "archived").execute()
    rows = pipeline.data or []

    def count_status(board, status):
        return sum(1 for r in rows if r["board_owner"] == board and r["status"] == status)

    date_str = datetime.now().strftime("%A, %B %d")

    body = f"""Hypnotiic CRM — Daily Digest
{date_str}

TODAY'S ACTIVITY
New prospects discovered:  {new_prospects.count or 0}
Audits completed:          {audited.count or 0}
Outreach sent:             {contacted.count or 0}
Replies received:          {replied.count or 0}
Calls booked:              {booked.count or 0}

PIPELINE SNAPSHOT

Max's Board
  Identified  {count_status('max', 'identified')}
  Audited     {count_status('max', 'audited')}
  Contacted   {count_status('max', 'contacted')}
  Replied     {count_status('max', 'replied')}
  Booked      {count_status('max', 'booked')}

Kathya's Board
  Identified  {count_status('kathya', 'identified')}
  Audited     {count_status('kathya', 'audited')}
  Contacted   {count_status('kathya', 'contacted')}
  Replied     {count_status('kathya', 'replied')}
  Booked      {count_status('kathya', 'booked')}

View full board: {settings.frontend_url}
"""

    resend.api_key = settings.resend_api_key
    recipients = [r for r in [settings.max_email, settings.kathya_email] if r]

    for recipient in recipients:
        try:
            resend.Emails.send({
                "from": settings.email_from,
                "to": [recipient],
                "subject": f"CRM Digest — {date_str}",
                "text": body,
            })
            logger.info(f"Daily digest sent to {recipient}")
        except Exception as e:
            logger.error(f"Digest failed for {recipient}: {e}")
