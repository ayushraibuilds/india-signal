"""API routes for signals — public leaderboard, signal history, and accuracy."""

from fastapi import APIRouter, Query
from typing import Optional

router = APIRouter()


@router.get("/today")
async def get_todays_signals(limit: int = Query(10, le=50)):
    """Get today's signals sorted by strength."""
    # TODO: Fetch from Supabase
    return {"signals": [], "count": 0, "date": "today"}


@router.get("/history/{symbol}")
async def get_signal_history(symbol: str, days: int = Query(30, le=90)):
    """Get signal history for a specific stock."""
    return {"symbol": symbol, "signals": [], "days": days}


@router.get("/accuracy")
async def get_signal_accuracy():
    """Public accuracy leaderboard — builds trust and SEO."""
    return {
        "accuracy_by_type": [],
        "overall_accuracy": None,
        "disclaimer": "Past signal accuracy does not guarantee future performance.",
    }


@router.get("/sectors")
async def get_sector_signals():
    """Sector-level aggregated signals."""
    return {"sectors": [], "date": "today"}
