"""
IndiaSignal — FastAPI Application
AI-powered quant signal generator for Indian markets.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import logging

from api.config import get_settings
from api.routes.signals import router as signals_router
from api.routes.subscribers import router as subscribers_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start ingestion scheduler on startup."""
    settings = get_settings()

    # Schedule hourly data ingestion
    from api.ingestion.pipeline import run_ingestion_pipeline
    scheduler.add_job(
        run_ingestion_pipeline,
        "interval",
        minutes=settings.ingestion_interval_minutes,
        id="ingestion_pipeline",
        replace_existing=True,
    )

    # Schedule daily signal delivery at 6:30 PM IST
    from api.services.delivery import deliver_daily_digest
    scheduler.add_job(
        deliver_daily_digest,
        "cron",
        hour=18, minute=30,
        timezone="Asia/Kolkata",
        id="daily_digest",
        replace_existing=True,
    )

    # Schedule outcome tracking at 4:30 PM IST (after market close)
    from api.analysis.outcome_tracker import track_signal_outcomes
    scheduler.add_job(
        track_signal_outcomes,
        "cron",
        hour=16, minute=30,
        timezone="Asia/Kolkata",
        id="outcome_tracker",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("🚀 IndiaSignal started — ingestion every %d min, delivery 6:30 PM, tracking 4:30 PM IST",
                settings.ingestion_interval_minutes)
    yield

    scheduler.shutdown()
    logger.info("🛑 IndiaSignal stopped")


app = FastAPI(
    title="IndiaSignal",
    description="AI-powered quantitative signal generator for Indian equity markets",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(signals_router, prefix="/api/signals", tags=["Signals"])
app.include_router(subscribers_router, prefix="/api/subscribers", tags=["Subscribers"])


@app.get("/health")
async def health():
    jobs = scheduler.get_jobs()
    return {
        "status": "ok",
        "service": "india-signal",
        "scheduled_jobs": len(jobs),
        "jobs": [{"id": j.id, "next_run": str(j.next_run_time)} for j in jobs],
    }
