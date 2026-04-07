"""
IndiaSignal — AI Quant Signal Generator Configuration
Free-tier-first: Groq → Gemini → Claude, Telegram for delivery, Supabase free tier.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "INFO"

    # ─── Supabase ─────────────────────────────────
    supabase_url: str = ""
    supabase_key: str = ""
    supabase_service_key: str = ""

    # ─── LLM (free first) ─────────────────────────
    groq_api_key: str = ""
    gemini_api_key: str = ""
    anthropic_api_key: str = ""

    # ─── Telegram (free delivery) ─────────────────
    telegram_bot_token: str = ""
    telegram_channel_id: str = ""

    # ─── Data Sources ─────────────────────────────
    bse_xbrl_base_url: str = "https://api.bseindia.com"
    nse_rss_url: str = "https://www.nseindia.com/api"

    # ─── Signal Config ────────────────────────────
    signal_threshold: float = 5.0
    ingestion_interval_minutes: int = 60
    backtest_years: int = 3

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
