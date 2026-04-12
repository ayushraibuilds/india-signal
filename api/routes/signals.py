"""
API routes for signals — today's signals, history, accuracy leaderboard, and backtest.
"""

from fastapi import APIRouter, Query
from typing import Optional

router = APIRouter()


@router.get("/today")
async def get_todays_signals(limit: int = Query(10, le=50)):
    """Get today's signals sorted by strength."""
    try:
        from api.utils.database import get_supabase
        db = get_supabase()
        if not db:
            return {"signals": [], "count": 0, "date": "today"}

        from datetime import datetime
        today = datetime.utcnow().strftime("%Y-%m-%d")
        result = db.table("signals").select("*").gte(
            "created_at", today
        ).order("score", desc=True).limit(limit).execute()

        return {
            "signals": result.data or [],
            "count": len(result.data or []),
            "date": today,
        }
    except Exception as e:
        return {"signals": [], "count": 0, "error": str(e)}


@router.get("/history/{symbol}")
async def get_signal_history(symbol: str, days: int = Query(30, le=90)):
    """Get signal history for a specific stock."""
    try:
        from api.utils.database import get_supabase
        db = get_supabase()
        if not db:
            return {"symbol": symbol, "signals": [], "days": days}

        from datetime import datetime, timedelta
        start = (datetime.utcnow() - timedelta(days=days)).isoformat()
        result = db.table("signals").select("*").eq(
            "company_symbol", symbol.upper()
        ).gte("created_at", start).order("created_at", desc=True).execute()

        return {
            "symbol": symbol.upper(),
            "signals": result.data or [],
            "days": days,
            "count": len(result.data or []),
        }
    except Exception as e:
        return {"symbol": symbol, "signals": [], "error": str(e)}


@router.get("/accuracy")
async def get_signal_accuracy():
    """Public accuracy leaderboard — builds trust and SEO."""
    from api.analysis.outcome_tracker import get_accuracy_stats
    stats = await get_accuracy_stats()
    stats["disclaimer"] = "Past signal accuracy does not guarantee future performance. " \
                          "This is data analysis only, not investment advice."
    return stats


@router.get("/sectors")
async def get_sector_signals():
    """Sector-level aggregated signals."""
    try:
        from api.utils.database import get_supabase
        db = get_supabase()
        if not db:
            return {"sectors": [], "date": "today"}

        from datetime import datetime
        today = datetime.utcnow().strftime("%Y-%m-%d")

        # Get today's signals
        result = db.table("signals").select(
            "company_symbol, score, direction, signal_type"
        ).gte("created_at", today).execute()

        signals = result.data or []
        if not signals:
            return {"sectors": [], "date": today}

        # Group by direction
        bullish = [s for s in signals if s.get("direction") == "bullish"]
        bearish = [s for s in signals if s.get("direction") == "bearish"]

        return {
            "summary": {
                "total_signals": len(signals),
                "bullish": len(bullish),
                "bearish": len(bearish),
                "market_mood": "bullish" if len(bullish) > len(bearish) else "bearish" if len(bearish) > len(bullish) else "neutral",
            },
            "top_bullish": sorted(bullish, key=lambda s: s.get("score", 0), reverse=True)[:5],
            "top_bearish": sorted(bearish, key=lambda s: s.get("score", 0))[:5],
            "date": today,
        }
    except Exception as e:
        return {"sectors": [], "error": str(e)}


@router.post("/backtest")
async def run_backtest(
    symbol: str,
    direction: str = "bullish",
    start_date: str = "2025-01-01",
):
    """
    Run a backtest for a given signal.
    Tests what would have happened at 5d, 10d, 20d holding periods.
    """
    from api.analysis.backtest import BacktestEngine
    engine = BacktestEngine()
    result = await engine.backtest_signal(symbol, start_date, direction)
    return result


@router.get("/trigger-ingestion")
async def trigger_ingestion():
    """Manually trigger the ingestion pipeline (dev/debug only)."""
    from api.ingestion.pipeline import run_ingestion_pipeline
    try:
        await run_ingestion_pipeline()
        return {"status": "completed"}
    except Exception as e:
        return {"status": "error", "error": str(e)}
