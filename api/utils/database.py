"""
Supabase database client for IndiaSignal.
Handles signal persistence, subscriber management, and outcome tracking.
"""

import logging
from typing import Optional
from api.config import get_settings

logger = logging.getLogger(__name__)

_client = None


def get_supabase():
    """Get or create the Supabase client singleton."""
    global _client
    if _client is not None:
        return _client

    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_key:
        logger.warning("⚠️ Supabase not configured — DB operations will be skipped")
        return None

    try:
        from supabase import create_client
        _client = create_client(settings.supabase_url, settings.supabase_key)
        logger.info("✅ Supabase connected")
        return _client
    except Exception as e:
        logger.error(f"Supabase connection failed: {e}")
        return None


async def save_signal(signal_data: dict) -> Optional[dict]:
    """Persist a generated signal."""
    db = get_supabase()
    if not db:
        return None
    try:
        result = db.table("signals").insert(signal_data).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        logger.error(f"Signal save failed: {e}")
        return None


async def save_raw_event(event_data: dict) -> Optional[dict]:
    """Persist a raw ingested event (filing, news article, etc.)."""
    db = get_supabase()
    if not db:
        return None
    try:
        result = db.table("raw_events").upsert(
            event_data, on_conflict="source_url"
        ).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        logger.error(f"Raw event save failed: {e}")
        return None


async def get_subscribers(tier: str = None) -> list:
    """Get active Telegram subscribers."""
    db = get_supabase()
    if not db:
        return []
    try:
        query = db.table("subscribers").select("*").eq("is_active", True)
        if tier:
            query = query.eq("tier", tier)
        result = query.execute()
        return result.data or []
    except Exception as e:
        logger.error(f"Subscriber fetch failed: {e}")
        return []
