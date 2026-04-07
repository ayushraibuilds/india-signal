"""
Ingestion pipeline orchestrator.
Runs all data sources and feeds into the extraction + scoring pipeline.
"""

import logging
from api.ingestion.bse_xbrl import (
    fetch_quarterly_results, fetch_corporate_announcements,
    fetch_insider_trading_data, fetch_bulk_deals,
)
from api.ingestion.hindi_news import scrape_hindi_articles, fetch_article_text
from api.analysis.extraction import extract_events_from_filing, extract_events_from_article
from api.analysis.scoring import score_signals, store_signals

logger = logging.getLogger(__name__)


async def run_ingestion_pipeline():
    """
    Master pipeline — runs hourly via APScheduler.
    1. Fetch data from all sources
    2. Extract structured events via LLM
    3. Score and store signals
    """
    logger.info("=== Starting ingestion pipeline ===")
    all_events = []

    # ─── Source 1: BSE Quarterly Results ──────────
    try:
        filings = await fetch_quarterly_results()
        for filing in filings[:20]:  # Limit to save LLM tokens
            events = await extract_events_from_filing(filing)
            all_events.extend(events)
        logger.info(f"Extracted {len(all_events)} events from BSE filings")
    except Exception as e:
        logger.error(f"BSE filing ingestion failed: {e}")

    # ─── Source 2: BSE Announcements ──────────────
    try:
        announcements = await fetch_corporate_announcements()
        for ann in announcements[:30]:
            events = await extract_events_from_filing(ann)
            all_events.extend(events)
    except Exception as e:
        logger.error(f"BSE announcements ingestion failed: {e}")

    # ─── Source 3: Hindi News ─────────────────────
    try:
        articles = await scrape_hindi_articles(max_per_source=10)
        for article in articles[:15]:
            text = await fetch_article_text(article["url"])
            if text:
                article["text"] = text
                events = await extract_events_from_article(article)
                all_events.extend(events)
    except Exception as e:
        logger.error(f"Hindi news ingestion failed: {e}")

    # ─── Source 4: Insider/Bulk Deals ─────────────
    try:
        insider_data = await fetch_insider_trading_data()
        bulk_deals = await fetch_bulk_deals()
        logger.info(f"Fetched {len(insider_data)} insider + {len(bulk_deals)} bulk deals")
        # TODO: Process into events
    except Exception as e:
        logger.error(f"Insider/bulk deal ingestion failed: {e}")

    # ─── Score & Store Signals ────────────────────
    if all_events:
        signals = await score_signals(all_events)
        await store_signals(signals)
        logger.info(f"Pipeline complete: {len(all_events)} events → {len(signals)} signals")
    else:
        logger.warning("Pipeline complete: no events extracted")
