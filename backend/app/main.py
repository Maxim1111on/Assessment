from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging

from app.config import get_settings
from app.routers import auth, prospects, audits, outreach
from app.routers.webhooks import sendgrid, meta, calendly

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()

scheduler = AsyncIOScheduler()


async def run_followup_job():
    """Send email 3 to any prospect who was contacted 4+ days ago with no reply."""
    from app.dependencies import get_supabase_admin
    from app.services.phase3_outreach.outreach_job import send_followup_email_3
    from datetime import datetime, timezone, timedelta

    supabase = get_supabase_admin()
    cutoff = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()

    # Prospects still in 'contacted' with no reply after 4 days
    stale = (
        supabase.table("prospects")
        .select("id")
        .eq("status", "contacted")
        .lt("contacted_at", cutoff)
        .execute()
    )
    for row in (stale.data or []):
        await send_followup_email_3(row["id"])


def setup_scheduler():
    """Register all background jobs."""

    # Phase 1 — Prospect discovery, runs nightly at 2am
    from app.services.phase1_discovery.discovery_job import run_discovery_job
    scheduler.add_job(
        run_discovery_job,
        CronTrigger(hour=2, minute=0),
        id="discovery_job",
        name="Nightly Prospect Discovery",
        replace_existing=True,
    )

    # Phase 2 — Content audit, runs every hour at :30
    from app.services.phase2_audit.audit_job import run_audit_job
    scheduler.add_job(
        run_audit_job,
        CronTrigger(minute=30),
        id="audit_job",
        name="Content Audit",
        replace_existing=True,
    )

    # Phase 3 — Outreach sending, runs every hour at :00
    from app.services.phase3_outreach.outreach_job import run_outreach_job
    scheduler.add_job(
        run_outreach_job,
        CronTrigger(minute=0),
        id="outreach_job",
        name="Outreach Sending",
        replace_existing=True,
    )

    # Phase 3b — Follow-up email 3 for non-replies (checks daily at noon)
    scheduler.add_job(
        run_followup_job,
        CronTrigger(hour=12, minute=0),
        id="followup_job",
        name="4-Day Follow-up Check",
        replace_existing=True,
    )

    # Daily digest email — sends at 7pm every day
    from app.services.phase5_booking.twilio_notifier import send_daily_digest
    scheduler.add_job(
        send_daily_digest,
        CronTrigger(hour=19, minute=0),
        id="daily_digest",
        name="Daily Pipeline Digest",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Scheduler started — discovery / audit / outreach / daily digest")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_scheduler()
    yield
    scheduler.shutdown()


app = FastAPI(
    title="Hypnotiic Outbound System",
    description="Kanban CRM + Automated Outreach Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(auth.router, prefix="/api")
app.include_router(prospects.router, prefix="/api")
app.include_router(audits.router, prefix="/api")
app.include_router(outreach.router, prefix="/api")

# Webhook routes
app.include_router(sendgrid.router, prefix="/api")
app.include_router(meta.router, prefix="/api")
app.include_router(calendly.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.post("/api/admin/jobs/trigger/{job_id}")
async def trigger_job(job_id: str):
    """Manually trigger any scheduled job."""
    import datetime
    job = scheduler.get_job(job_id)
    if not job:
        return {"error": f"Job '{job_id}' not found. Available: discovery_job, audit_job, outreach_job, daily_digest"}
    job.modify(next_run_time=datetime.datetime.now())
    return {"message": f"Job '{job_id}' triggered"}
