"""
IndiaSignal — FastAPI Application
AI-powered quant signal generator for Indian markets.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from api.config import get_settings
from api.routes.signals import router as signals_router
from api.routes.subscribers import router as subscribers_router


scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start ingestion scheduler on startup."""
    settings = get_settings()

    # Schedule data ingestion pipeline
    from api.ingestion.pipeline import run_ingestion_pipeline
    scheduler.add_job(
        run_ingestion_pipeline,
        "interval",
        minutes=settings.ingestion_interval_minutes,
        id="ingestion_pipeline",
    )

    # Schedule daily signal delivery at 6:30 PM IST
    from api.services.delivery import deliver_daily_digest
    scheduler.add_job(
        deliver_daily_digest,
        "cron",
        hour=18, minute=30,
        timezone="Asia/Kolkata",
        id="daily_digest",
    )

    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(
    title="IndiaSignal",
    description="AI-powered quantitative signal generator for Indian equity markets",
    version="0.1.0",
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
    return {"status": "ok", "service": "india-signal"}
