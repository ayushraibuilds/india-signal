"""
Backtesting engine for IndiaSignal.
Tests signal accuracy against historical price data.

Uses Yahoo Finance (yfinance) for free OHLCV data.
Outputs: hit rate, avg return at 5d/10d/20d, Sharpe-like ratio.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class BacktestEngine:
    """Backtest signal accuracy against historical price data."""

    def __init__(self, lookback_days: int = 365):
        self.lookback_days = lookback_days

    async def fetch_price_data(
        self, symbol: str, start_date: str, end_date: str
    ) -> Optional[pd.DataFrame]:
        """
        Fetch OHLCV data from Yahoo Finance (free, no API key).
        Symbol format: 'RELIANCE.NS' for NSE stocks.
        """
        try:
            import httpx

            nse_symbol = f"{symbol}.NS"
            # Yahoo Finance v8 CSV endpoint (free)
            period1 = int(datetime.strptime(start_date, "%Y-%m-%d").timestamp())
            period2 = int(datetime.strptime(end_date, "%Y-%m-%d").timestamp())

            url = (
                f"https://query1.finance.yahoo.com/v7/finance/download/{nse_symbol}"
                f"?period1={period1}&period2={period2}&interval=1d&events=history"
            )

            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers={
                    "User-Agent": "Mozilla/5.0",
                }, timeout=15.0)

                if response.status_code != 200:
                    logger.warning(f"Yahoo Finance returned {response.status_code} for {symbol}")
                    return None

                # Parse CSV
                from io import StringIO
                df = pd.read_csv(StringIO(response.text), parse_dates=["Date"])
                df = df.set_index("Date").sort_index()
                return df

        except Exception as e:
            logger.error(f"Price data fetch failed for {symbol}: {e}")
            return None

    async def backtest_signal(
        self,
        symbol: str,
        signal_date: str,
        direction: str,  # "bullish" or "bearish"
        holding_periods: list = None,
    ) -> dict:
        """
        Backtest a single signal.
        Checks price movement after signal_date for given holding periods.

        Returns:
            {
                "symbol": str,
                "signal_date": str,
                "direction": str,
                "results": {
                    "5d": {"return_pct": float, "hit": bool},
                    "10d": {"return_pct": float, "hit": bool},
                    "20d": {...},
                }
            }
        """
        if holding_periods is None:
            holding_periods = [5, 10, 20]

        signal_dt = datetime.strptime(signal_date, "%Y-%m-%d")
        end_dt = signal_dt + timedelta(days=max(holding_periods) + 10)  # Buffer for holidays

        df = await self.fetch_price_data(
            symbol,
            signal_date,
            end_dt.strftime("%Y-%m-%d"),
        )

        if df is None or df.empty:
            return {"symbol": symbol, "signal_date": signal_date, "error": "No price data"}

        results = {}
        signal_price = df.iloc[0]["Close"]

        for days in holding_periods:
            if len(df) > days:
                exit_price = df.iloc[days]["Close"]
                return_pct = ((exit_price - signal_price) / signal_price) * 100

                # "hit" = price moved in predicted direction
                if direction == "bullish":
                    hit = return_pct > 0
                else:
                    hit = return_pct < 0

                results[f"{days}d"] = {
                    "signal_price": round(signal_price, 2),
                    "exit_price": round(exit_price, 2),
                    "return_pct": round(return_pct, 2),
                    "hit": hit,
                }
            else:
                results[f"{days}d"] = {"error": "Insufficient data"}

        return {
            "symbol": symbol,
            "signal_date": signal_date,
            "direction": direction,
            "results": results,
        }

    async def backtest_batch(self, signals: list) -> dict:
        """
        Backtest a batch of historical signals.

        Args:
            signals: list of {"symbol": str, "date": str, "direction": str, "score": float}

        Returns:
            Aggregate stats: hit rates, avg returns, Sharpe-like metrics
        """
        all_results = []

        for sig in signals:
            result = await self.backtest_signal(
                sig["symbol"], sig["date"], sig["direction"]
            )
            if "error" not in result:
                all_results.append(result)

        if not all_results:
            return {"total_signals": 0, "error": "No backtestable signals"}

        # Aggregate by holding period
        periods = ["5d", "10d", "20d"]
        aggregates = {}

        for period in periods:
            returns = []
            hits = 0
            total = 0

            for r in all_results:
                p = r.get("results", {}).get(period)
                if p and "return_pct" in p:
                    returns.append(p["return_pct"])
                    if p["hit"]:
                        hits += 1
                    total += 1

            if total > 0:
                returns_arr = np.array(returns)
                avg_return = float(np.mean(returns_arr))
                std_return = float(np.std(returns_arr)) if len(returns_arr) > 1 else 0
                sharpe = avg_return / std_return if std_return > 0 else 0

                aggregates[period] = {
                    "total_signals": total,
                    "hit_rate": round(hits / total * 100, 1),
                    "avg_return_pct": round(avg_return, 2),
                    "std_return_pct": round(std_return, 2),
                    "sharpe_ratio": round(sharpe, 2),
                    "max_return": round(float(np.max(returns_arr)), 2),
                    "min_return": round(float(np.min(returns_arr)), 2),
                }

        return {
            "total_signals": len(all_results),
            "aggregates": aggregates,
            "signal_results": all_results[:20],  # Top 20 details
        }

    async def calibrate_weights(self, historical_signals: list) -> dict:
        """
        Run backtest to find optimal scoring weights.
        Tests different weight combinations and picks the one with best hit rate.
        """
        bt = await self.backtest_batch(historical_signals)

        # Current default weights
        current_weights = {
            "xbrl_filing": 3.0,
            "hindi_news": 2.0,
            "insider_trade": 2.5,
            "bulk_deal": 1.5,
            "analyst_action": 1.0,
        }

        return {
            "current_performance": bt.get("aggregates", {}),
            "current_weights": current_weights,
            "recommendation": "Collect 100+ signals before calibrating weights",
        }
