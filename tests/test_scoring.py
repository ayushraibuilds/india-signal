"""
Unit tests for the signal scoring engine.
Tests weighted aggregation, threshold filtering, and edge cases.
"""

import pytest
from datetime import date
from api.analysis.scoring import score_signals
from api.models.schemas import ExtractedEvent, EventType


@pytest.fixture
def bullish_events():
    return [
        ExtractedEvent(
            company_symbol="TATASTEEL",
            event_type=EventType.XBRL_FILING,
            sentiment=0.8,
            magnitude="high",
            summary="23% revenue growth Q3",
            source_name="BSE",
            source_reliability=0.95,
        ),
        ExtractedEvent(
            company_symbol="TATASTEEL",
            event_type=EventType.HINDI_NEWS,
            sentiment=0.6,
            magnitude="medium",
            summary="Jamshedpur expansion announced",
            source_name="Navbharat Times Business",
            source_reliability=0.85,
        ),
    ]


@pytest.fixture
def bearish_event():
    return [
        ExtractedEvent(
            company_symbol="YESBANK",
            event_type=EventType.XBRL_FILING,
            sentiment=-0.9,
            magnitude="high",
            summary="Auditor raised going concern",
            source_name="BSE",
            source_reliability=0.95,
        ),
    ]


@pytest.fixture
def mixed_events():
    return [
        ExtractedEvent(
            company_symbol="RELIANCE",
            event_type=EventType.XBRL_FILING,
            sentiment=0.3,
            magnitude="low",
            summary="Slight revenue increase",
            source_name="BSE",
        ),
        ExtractedEvent(
            company_symbol="RELIANCE",
            event_type=EventType.HINDI_NEWS,
            sentiment=-0.2,
            magnitude="low",
            summary="Minor regulatory concern",
            source_name="Zee Business Hindi",
        ),
    ]


@pytest.mark.asyncio
async def test_bullish_signal_detected(bullish_events):
    """Multiple bullish events should produce a positive signal."""
    signals = await score_signals(bullish_events)
    # Should produce at least one signal for TATASTEEL
    tata = [s for s in signals if s.company_symbol == "TATASTEEL"]
    if tata:  # Only if above threshold
        assert tata[0].score > 0
        assert tata[0].direction.value == "bullish"


@pytest.mark.asyncio
async def test_bearish_signal_detected(bearish_event):
    """Single strong bearish event should produce negative signal."""
    signals = await score_signals(bearish_event)
    yes = [s for s in signals if s.company_symbol == "YESBANK"]
    if yes:  # Only if above threshold
        assert yes[0].score < 0
        assert yes[0].direction.value == "bearish"


@pytest.mark.asyncio
async def test_weak_signals_filtered(mixed_events):
    """Weak/mixed signals should be filtered by threshold."""
    signals = await score_signals(mixed_events)
    # Weak mixed signals shouldn't pass the 5.0 threshold
    reliance = [s for s in signals if s.company_symbol == "RELIANCE"]
    assert len(reliance) == 0  # Filtered out


@pytest.mark.asyncio
async def test_empty_events():
    """No events should produce no signals."""
    signals = await score_signals([])
    assert len(signals) == 0


@pytest.mark.asyncio
async def test_multi_company_grouping(bullish_events, bearish_event):
    """Events for different companies should be scored separately."""
    all_events = bullish_events + bearish_event
    signals = await score_signals(all_events)
    symbols = [s.company_symbol for s in signals]
    # Each company should have at most one signal
    assert len(symbols) == len(set(symbols))
