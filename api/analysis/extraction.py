"""
LLM-powered extraction of structured events from raw data.
Turns BSE filings and Hindi articles into {company, event_type, sentiment, magnitude}.
"""

import json
import logging
from api.utils.llm import get_llm_response
from api.services.entity_resolver import resolve_entity
from api.models.schemas import ExtractedEvent, EventType

logger = logging.getLogger(__name__)

FILING_PROMPT = """Extract key financial signals from this BSE filing/announcement.

Filing data: {data}

Return JSON array of events:
[{{
  "company_name": "string",
  "event_type": "xbrl_filing|nse_announcement",
  "sentiment": float (-1.0 bearish to 1.0 bullish),
  "magnitude": "low|medium|high",
  "summary": "One-line signal summary under 100 chars"
}}]

Focus on:
- Revenue vs cash flow divergence (bearish if revenue up but CFO down)
- Auditor changes or qualifications (very bearish)
- Related party transaction spikes (bearish)
- Management guidance changes (bearish if downgraded)
- Strong earnings surprises (bullish if >15% beat)

Return [] if no meaningful signal found. Max 3 events per filing."""

ARTICLE_PROMPT = """Extract investment-relevant signals from this Hindi business news article.

Source: {source} (credibility: {credibility})
Title: {title}
Article text: {text}

Return JSON array:
[{{
  "company_name": "string — exact company name mentioned",
  "event_type": "hindi_news",
  "sentiment": float (-1.0 to 1.0),
  "magnitude": "low|medium|high",
  "summary": "One-line signal in English, under 100 chars"
}}]

Focus on:
- Order wins, contracts, government tenders (bullish)
- Plant shutdowns, labor issues, regulatory actions (bearish)
- Dealer/distributor channel checks (demand signals)
- State government policy beneficiaries

Ignore: Opinion pieces, general market commentary, sponsored content.
Return [] if no actionable signal. Max 3 events per article."""


async def extract_events_from_filing(filing: dict) -> list[ExtractedEvent]:
    """Extract structured events from a BSE filing."""
    try:
        resp = await get_llm_response(
            FILING_PROMPT.format(data=json.dumps(filing)[:2000]),
            "Extract events", json_mode=True, temperature=0.1,
        )
        raw_events = json.loads(resp)
        if not isinstance(raw_events, list):
            raw_events = [raw_events]

        events = []
        for re in raw_events:
            entity = await resolve_entity(re.get("company_name", ""), json.dumps(filing)[:500])
            if entity["symbol"]:
                events.append(ExtractedEvent(
                    company_symbol=entity["symbol"],
                    event_type=EventType.XBRL_FILING,
                    sentiment=re.get("sentiment", 0),
                    magnitude=re.get("magnitude", "medium"),
                    summary=re.get("summary", ""),
                    source_name="BSE",
                    source_reliability=0.95,
                ))
        return events

    except Exception as e:
        logger.error(f"Filing extraction failed: {e}")
        return []


async def extract_events_from_article(article: dict) -> list[ExtractedEvent]:
    """Extract structured events from a Hindi news article."""
    try:
        resp = await get_llm_response(
            ARTICLE_PROMPT.format(
                source=article["source"], credibility=article["credibility"],
                title=article["title"], text=article.get("text", "")[:2000],
            ),
            "Extract events", json_mode=True, temperature=0.1,
        )
        raw_events = json.loads(resp)
        if not isinstance(raw_events, list):
            raw_events = [raw_events]

        events = []
        for re in raw_events:
            entity = await resolve_entity(re.get("company_name", ""), article.get("text", "")[:500])
            if entity["symbol"]:
                events.append(ExtractedEvent(
                    company_symbol=entity["symbol"],
                    event_type=EventType.HINDI_NEWS,
                    sentiment=re.get("sentiment", 0),
                    magnitude=re.get("magnitude", "medium"),
                    summary=re.get("summary", ""),
                    source_url=article.get("url"),
                    source_name=article["source"],
                    source_reliability=article.get("credibility", 0.7),
                ))
        return events

    except Exception as e:
        logger.error(f"Article extraction failed: {e}")
        return []
