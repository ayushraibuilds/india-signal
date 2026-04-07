"""
Signal scoring engine.
Aggregates extracted events into company-level signal scores (-10 to +10).
Only surfaces signals with |score| > threshold (default 5.0).
"""

import logging
from collections import defaultdict
from datetime import date
from api.models.schemas import ExtractedEvent, Signal, SignalDirection, SignalType
from api.config import get_settings

logger = logging.getLogger(__name__)

# Weight multipliers per event source
SOURCE_WEIGHTS = {
    "BSE": 1.0,
    "NSE": 1.0,
    "Navbharat Times Business": 0.85,
    "Economic Times Hindi": 0.90,
    "Zee Business Hindi": 0.80,
}

# Magnitude multipliers
MAGNITUDE_MULT = {"low": 0.5, "medium": 1.0, "high": 2.0}

# Recency decay — events from today weight more than yesterday
RECENCY_WEIGHTS = {0: 1.0, 1: 0.8, 2: 0.6, 3: 0.4}


async def score_signals(events: list[ExtractedEvent]) -> list[Signal]:
    """
    Aggregate events per company into a single signal score.

    Score = Σ(sentiment × magnitude × source_weight × recency_decay)
    Normalized to [-10, +10] range.
    """
    settings = get_settings()

    # Group events by company
    company_events: dict[str, list[ExtractedEvent]] = defaultdict(list)
    for event in events:
        company_events[event.company_symbol].append(event)

    signals = []

    for symbol, sym_events in company_events.items():
        raw_score = 0.0
        evidence = []

        for event in sym_events:
            # Calculate weighted contribution
            source_weight = SOURCE_WEIGHTS.get(event.source_name, 0.7)
            magnitude = MAGNITUDE_MULT.get(event.magnitude, 1.0)

            days_ago = (date.today() - event.event_date).days
            recency = RECENCY_WEIGHTS.get(min(days_ago, 3), 0.3)

            contribution = event.sentiment * magnitude * source_weight * recency
            raw_score += contribution

            evidence.append({
                "source": event.source_name,
                "summary": event.summary,
                "sentiment": event.sentiment,
                "magnitude": event.magnitude,
                "contribution": round(contribution, 3),
            })

        # Normalize to [-10, +10]
        # Cap based on number of events (more evidence = higher cap)
        max_possible = len(sym_events) * 2.0  # Max contribution per event
        if max_possible > 0:
            score = (raw_score / max_possible) * 10
        else:
            score = 0

        score = max(-10, min(10, score))

        # Only surface strong signals
        if abs(score) < settings.signal_threshold:
            continue

        direction = (
            SignalDirection.BULLISH if score > 0
            else SignalDirection.BEARISH if score < 0
            else SignalDirection.NEUTRAL
        )

        # Map to signal type based on dominant event source
        signal_type = _infer_signal_type(sym_events)

        signals.append(Signal(
            company_symbol=symbol,
            company_name=symbol,  # TODO: lookup canonical name
            signal_type=signal_type,
            direction=direction,
            score=round(score, 2),
            confidence=min(1.0, len(sym_events) / 5),  # More events = higher confidence
            evidence=evidence,
            explanation=f"{len(sym_events)} events detected. Score: {score:.1f}/10",
        ))

    logger.info(f"Scored {len(signals)} signals from {len(events)} events")
    return signals


def _infer_signal_type(events: list[ExtractedEvent]) -> SignalType:
    """Infer the primary signal type from event composition."""
    type_map = {
        "xbrl_filing": SignalType.EARNINGS_SURPRISE,
        "nse_announcement": SignalType.AUDITOR_CHANGE,
        "hindi_news": SignalType.HINDI_MEDIA_SENTIMENT,
        "insider_deal": SignalType.INSIDER_ACTIVITY,
        "bulk_deal": SignalType.INSIDER_ACTIVITY,
    }

    # Most common event type wins
    type_counts = defaultdict(int)
    for e in events:
        type_counts[e.event_type.value] += 1

    dominant = max(type_counts, key=type_counts.get) if type_counts else "hindi_news"
    return type_map.get(dominant, SignalType.HINDI_MEDIA_SENTIMENT)


async def store_signals(signals: list[Signal]):
    """Store signals in Supabase for delivery and historical tracking."""
    # TODO: Implement Supabase storage
    for signal in signals:
        logger.info(
            f"Signal: {signal.company_symbol} | "
            f"{signal.direction.value} | "
            f"Score: {signal.score} | "
            f"Type: {signal.signal_type.value}"
        )
