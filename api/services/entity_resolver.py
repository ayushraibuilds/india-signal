"""
Entity Resolution — maps company mentions to canonical NSE/BSE symbols.
3-tier system: exact match → context-based → low-confidence flag.
"""

import json
import logging
from typing import Optional
from api.utils.llm import get_llm_response

logger = logging.getLogger(__name__)

# Tier 1: Alias table — common names → NSE symbol
# Built from the comprehensive seed script (96 companies, 500+ aliases)
try:
    from scripts.seed_entities import build_alias_table
    ENTITY_ALIASES = build_alias_table()
except ImportError:
    # Fallback if seed script not importable
    ENTITY_ALIASES = {
        "tcs": "TCS", "tata consultancy": "TCS",
        "reliance": "RELIANCE", "reliance industries": "RELIANCE", "jio": "RELIANCE",
        "jio financial": "JIOFIN", "infosys": "INFY", "infy": "INFY",
        "hdfc bank": "HDFCBANK", "hdfc": "HDFCBANK",
        "sbi": "SBIN", "state bank": "SBIN",
        "airtel": "BHARTIARTL", "l&t": "LT",
        "adani enterprises": "ADANIENT",
        "tata motors": "TATAMOTORS", "tata steel": "TATASTEEL",
        "रिलायंस": "RELIANCE", "टाटा मोटर्स": "TATAMOTORS",
        "टाटा स्टील": "TATASTEEL", "इंफोसिस": "INFY",
        "एचडीएफसी": "HDFCBANK", "एसबीआई": "SBIN",
    }


def resolve_entity_tier1(text: str) -> Optional[str]:
    """Tier 1: Exact alias match (fastest, highest confidence)."""
    if not text or not text.strip():
        return None
    text_lower = text.lower().strip()
    # Try exact match first
    result = ENTITY_ALIASES.get(text_lower)
    if result:
        return result
    # Try original text (for Hindi which doesn't need lowercasing)
    return ENTITY_ALIASES.get(text.strip())


async def resolve_entity_tier2(text: str, context: str) -> Optional[dict]:
    """
    Tier 2: Context-based disambiguation using LLM.
    Used when Tier 1 fails — e.g., "Tata" without specifying which Tata.
    """
    prompt = """You are an Indian stock market entity resolver.
Given a company mention and its surrounding article context, identify the exact NSE symbol.

Company mention: "{mention}"
Context: "{context}"

Common ambiguous names:
- "Tata" → could be TCS, TATAMOTORS, TATASTEEL, TATAPOWER, TATACHEM, TATACONSUM
- "Reliance" → could be RELIANCE (Industries), JIOFIN
- "Bajaj" → could be BAJFINANCE, BAJAJFINSV, BAJAJ-AUTO

Return JSON: {{"symbol": "NSE_SYMBOL", "confidence": 0.0-1.0, "reasoning": "..."}}
If confidence < 0.8, set symbol to null."""

    try:
        resp = await get_llm_response(
            prompt.format(mention=text, context=context[:500]),
            text, json_mode=True, temperature=0.1,
        )
        data = json.loads(resp)

        if data.get("confidence", 0) >= 0.8 and data.get("symbol"):
            return {"symbol": data["symbol"], "confidence": data["confidence"]}

        return None  # Low confidence → Tier 3

    except Exception as e:
        logger.error(f"Tier 2 entity resolution failed: {e}")
        return None


async def resolve_entity(mention: str, context: str = "") -> dict:
    """
    Full 3-tier entity resolution.
    Returns: {"symbol": str|None, "confidence": float, "tier": 1|2|3}
    """
    # Tier 1: Exact match
    symbol = resolve_entity_tier1(mention)
    if symbol:
        return {"symbol": symbol, "confidence": 1.0, "tier": 1}

    # Tier 2: LLM context-based
    if context:
        result = await resolve_entity_tier2(mention, context)
        if result:
            return {**result, "tier": 2}

    # Tier 3: Low confidence — flag for exclusion
    logger.warning(f"Entity unresolved: '{mention}' — excluding from signals")
    return {"symbol": None, "confidence": 0.0, "tier": 3}
