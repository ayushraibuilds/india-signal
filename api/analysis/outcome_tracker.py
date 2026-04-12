"""
Signal outcome tracker.
Automatically checks price movement after signals are generated.
Updates the accuracy leaderboard.
"""

import logging
from datetime import datetime, timedelta
from api.analysis.backtest import BacktestEngine

logger = logging.getLogger(__name__)
backtest = BacktestEngine()


async def track_signal_outcomes():
    """
    Daily job: check outcomes for signals that are 5, 10, and 20 days old.
    Called by APScheduler after market close (4 PM IST).
    """
    try:
        from api.utils.database import get_supabase
        db = get_supabase()
        if not db:
            logger.warning("Supabase not configured — skipping outcome tracking")
            return

        today = datetime.utcnow().date()

        # Check signals from 5, 10, and 20 trading days ago
        for days, period_key in [(7, "5d"), (14, "10d"), (28, "20d")]:
            check_date = (today - timedelta(days=days)).isoformat()
            check_end = (today - timedelta(days=days-2)).isoformat()

            # Get signals that haven't been tracked for this period yet
            result = db.table("signals").select("*").gte(
                "created_at", check_date
            ).lte(
                "created_at", check_end
            ).is_(f"outcome_{period_key}", "null").execute()

            signals = result.data or []
            logger.info(f"Tracking {len(signals)} signals for {period_key} outcome")

            for signal in signals:
                try:
                    bt_result = await backtest.backtest_signal(
                        symbol=signal["company_symbol"],
                        signal_date=signal["created_at"][:10],
                        direction=signal["direction"],
                        holding_periods=[int(period_key.replace("d", ""))],
                    )

                    period_result = bt_result.get("results", {}).get(period_key, {})
                    if "return_pct" in period_result:
                        db.table("signals").update({
                            f"outcome_{period_key}": {
                                "return_pct": period_result["return_pct"],
                                "hit": period_result["hit"],
                                "signal_price": period_result.get("signal_price"),
                                "exit_price": period_result.get("exit_price"),
                                "tracked_at": datetime.utcnow().isoformat(),
                            }
                        }).eq("id", signal["id"]).execute()

                        status = "✅" if period_result["hit"] else "❌"
                        logger.info(
                            f"{status} {signal['company_symbol']} {period_key}: "
                            f"{period_result['return_pct']:+.1f}%"
                        )

                except Exception as e:
                    logger.error(f"Outcome tracking failed for {signal.get('company_symbol')}: {e}")

    except Exception as e:
        logger.error(f"Signal outcome tracking failed: {e}")


async def get_accuracy_stats() -> dict:
    """
    Calculate overall signal accuracy for the public leaderboard.
    Returns accuracy by signal type, direction, and time period.
    """
    try:
        from api.utils.database import get_supabase
        db = get_supabase()
        if not db:
            return _empty_stats()

        # Get all signals with outcomes
        result = db.table("signals").select(
            "company_symbol, signal_type, direction, score, "
            "outcome_5d, outcome_10d, outcome_20d"
        ).not_.is_("outcome_5d", "null").execute()

        signals = result.data or []
        if not signals:
            return _empty_stats()

        # Calculate aggregate stats
        stats = {
            "total_tracked": len(signals),
            "by_period": {},
            "by_signal_type": {},
            "by_direction": {},
        }

        for period in ["5d", "10d", "20d"]:
            key = f"outcome_{period}"
            tracked = [s for s in signals if s.get(key)]
            if tracked:
                hits = len([s for s in tracked if s[key].get("hit")])
                returns = [s[key]["return_pct"] for s in tracked if "return_pct" in s[key]]
                stats["by_period"][period] = {
                    "total": len(tracked),
                    "hits": hits,
                    "accuracy": round(hits / len(tracked) * 100, 1),
                    "avg_return": round(sum(returns) / len(returns), 2) if returns else 0,
                }

        # By signal type
        signal_types = set(s.get("signal_type", "") for s in signals)
        for st in signal_types:
            type_signals = [s for s in signals if s.get("signal_type") == st]
            tracked_5d = [s for s in type_signals if s.get("outcome_5d")]
            if tracked_5d:
                hits = len([s for s in tracked_5d if s["outcome_5d"].get("hit")])
                stats["by_signal_type"][st] = {
                    "total": len(tracked_5d),
                    "accuracy_5d": round(hits / len(tracked_5d) * 100, 1),
                }

        # By direction
        for direction in ["bullish", "bearish"]:
            dir_signals = [s for s in signals if s.get("direction") == direction]
            tracked_5d = [s for s in dir_signals if s.get("outcome_5d")]
            if tracked_5d:
                hits = len([s for s in tracked_5d if s["outcome_5d"].get("hit")])
                stats["by_direction"][direction] = {
                    "total": len(tracked_5d),
                    "accuracy_5d": round(hits / len(tracked_5d) * 100, 1),
                }

        return stats

    except Exception as e:
        logger.error(f"Accuracy stats calculation failed: {e}")
        return _empty_stats()


def _empty_stats():
    return {
        "total_tracked": 0,
        "by_period": {},
        "by_signal_type": {},
        "by_direction": {},
        "disclaimer": "Not enough data for accuracy stats yet.",
    }
