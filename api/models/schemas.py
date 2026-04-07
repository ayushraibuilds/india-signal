"""
IndiaSignal — Pydantic models for signals, companies, and subscribers.
"""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from datetime import datetime, date
from uuid import uuid4


class SignalDirection(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


class SignalType(str, Enum):
    EARNINGS_SURPRISE = "earnings_surprise"
    REVENUE_CFO_DIVERGENCE = "revenue_cfo_divergence"
    RELATED_PARTY_SPIKE = "related_party_spike"
    AUDITOR_CHANGE = "auditor_change"
    GUIDANCE_SHIFT = "guidance_shift"
    ANALYST_PUSHBACK = "analyst_pushback"
    HINDI_MEDIA_SENTIMENT = "hindi_media_sentiment"
    GOVT_CONTRACT = "govt_contract"
    PROMOTER_PLEDGE = "promoter_pledge"
    INSIDER_ACTIVITY = "insider_activity"


class EventType(str, Enum):
    XBRL_FILING = "xbrl_filing"
    NSE_ANNOUNCEMENT = "nse_announcement"
    HINDI_NEWS = "hindi_news"
    EARNINGS_CALL = "earnings_call"
    INSIDER_DEAL = "insider_deal"
    BULK_DEAL = "bulk_deal"


class SubscriberTier(str, Enum):
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


# ─── Company / Entity ────────────────────────────

class Company(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    nse_symbol: str
    bse_code: Optional[str] = None
    isin: str
    canonical_name: str
    aliases: list[str] = Field(default_factory=list)
    hindi_aliases: list[str] = Field(default_factory=list)
    sector: Optional[str] = None
    market_cap_cr: Optional[float] = None
    is_nifty_500: bool = False


# ─── Extracted Event ──────────────────────────────

class ExtractedEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    company_symbol: str
    event_type: EventType
    sentiment: float = Field(ge=-1, le=1, description="-1 bearish to +1 bullish")
    magnitude: str = "medium"  # low, medium, high
    summary: str
    source_url: Optional[str] = None
    source_name: str = ""
    source_reliability: float = Field(ge=0, le=1, default=0.7)
    raw_text: Optional[str] = None
    extracted_at: datetime = Field(default_factory=datetime.utcnow)
    event_date: date = Field(default_factory=date.today)


# ─── Signal Score ─────────────────────────────────

class Signal(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    company_symbol: str
    company_name: str
    signal_type: SignalType
    direction: SignalDirection
    score: float = Field(ge=-10, le=10, description="-10 bearish to +10 bullish")
    confidence: float = Field(ge=0, le=1)
    evidence: list[dict] = Field(default_factory=list)
    historical_accuracy: Optional[float] = None
    explanation: str = ""
    signal_date: date = Field(default_factory=date.today)
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ─── Backtest Result ─────────────────────────────

class BacktestResult(BaseModel):
    signal_type: SignalType
    threshold: float
    sample_size: int
    avg_5d_return: float
    avg_10d_return: float
    std_5d_return: float
    win_rate: float
    sharpe_ratio: float
    last_updated: datetime = Field(default_factory=datetime.utcnow)


# ─── Subscriber ──────────────────────────────────

class Subscriber(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    email: Optional[str] = None
    telegram_id: Optional[str] = None
    tier: SubscriberTier = SubscriberTier.FREE
    watchlist: list[str] = Field(default_factory=list)
    max_watchlist: int = 10
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
