from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging

from app.config import get_settings
from app.routers import auth, prospects, audits, outreach
from app.routers.webhooks import sendgrid, meta, calendly, phantombuster

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()

scheduler = AsyncIOScheduler()


def setup_scheduler():
    """Register all background automation jobs with APScheduler."""

    # Phase 1: Discovery — runs nightly at 2am
    from app.services.phase1_discovery.discovery_job import run_discovery_job
    scheduler.add_job(
        run_discovery_job,
        CronTrigger(hour=2, minute=0),
        id="discovery_job",
        name="Nightly Prospect Discovery",
        replace_existing=True,
    )

    # Phase 2: Audit — runs every 2 hours
    from app.services.phase2_audit.audit_job import run_audit_job
    scheduler.add_job(
        run_audit_job,
        CronTrigger(minute=30),  # Every hour at :30
        id="audit_job",
        name="Content Audit Job",
        replace_existing=True,
    )

    # Phase 3: Outreach — runs every hour
    from app.services.phase3_outreach.outreach_job import run_outreach_job
    scheduler.add_job(
        run_outreach_job,
        CronTrigger(minute=0),  # Every hour at :00
        id="outreach_job",
        name="Outreach Sending Job",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Scheduler started with all automation jobs")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_scheduler()
    yield
    # Shutdown
    scheduler.shutdown()
    logger.info("Scheduler stopped")


app = FastAPI(
    title="Hypnotiic Outbound System",
    description="Kanban CRM + Automated Outreach Engine",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router, prefix="/api")
app.include_router(prospects.router, prefix="/api")
app.include_router(audits.router, prefix="/api")
app.include_router(outreach.router, prefix="/api")
app.include_router(sendgrid.router, prefix="/api")
app.include_router(meta.router, prefix="/api")
app.include_router(calendly.router, prefix="/api")
app.include_router(phantombuster.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.post("/api/admin/jobs/trigger/{job_id}")
async def trigger_job(job_id: str):
    """Manually trigger a background job (dev/ops use)."""
    job = scheduler.get_job(job_id)
    if not job:
        return {"error": f"Job '{job_id}' not found"}
    job.modify(next_run_time=__import__("datetime").datetime.now())
    return {"message": f"Job '{job_id}' triggered"}
