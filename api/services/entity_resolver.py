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
# This is the most critical data asset. Seed with top companies, grow over time.
ENTITY_ALIASES = {
    # Tata group
    "tata consultancy": "TCS", "tcs": "TCS", "tata tech": "TATATECH",
    "tata motors": "TATAMOTORS", "tata steel": "TATASTEEL",
    "tata power": "TATAPOWER", "tata chemicals": "TATACHEM",
    "tata consumer": "TATACONSUM", "tata elxsi": "TATAELXSI",
    # Reliance group
    "reliance": "RELIANCE", "reliance industries": "RELIANCE",
    "jio": "RELIANCE", "jio financial": "JIOFIN",
    # Infosys
    "infosys": "INFY", "infy": "INFY",
    # HDFC
    "hdfc bank": "HDFCBANK", "hdfc": "HDFCBANK",
    "hdfc life": "HDFCLIFE", "hdfc amc": "HDFCAMC",
    # ICICI
    "icici bank": "ICICIBANK", "icici": "ICICIBANK",
    "icici prudential": "ICICIPRULI", "icici lombard": "ICICIGI",
    # Adani
    "adani enterprises": "ADANIENT", "adani ports": "ADANIPORTS",
    "adani green": "ADANIGREEN", "adani power": "ADANIPOWER",
    # Others
    "wipro": "WIPRO", "hcl tech": "HCLTECH", "hcl technologies": "HCLTECH",
    "bharti airtel": "BHARTIARTL", "airtel": "BHARTIARTL",
    "asian paints": "ASIANPAINT", "maruti": "MARUTI", "maruti suzuki": "MARUTI",
    "sun pharma": "SUNPHARMA", "bajaj finance": "BAJFINANCE",
    "bajaj finserv": "BAJAJFINSV", "kotak": "KOTAKBANK", "kotak mahindra": "KOTAKBANK",
    "itc": "ITC", "sbi": "SBIN", "state bank": "SBIN",
    "axis bank": "AXISBANK", "l&t": "LT", "larsen": "LT",
    # Hindi aliases
    "रिलायंस": "RELIANCE", "टाटा मोटर्स": "TATAMOTORS",
    "टाटा स्टील": "TATASTEEL", "इंफोसिस": "INFY",
    "एचडीएफसी": "HDFCBANK", "एसबीआई": "SBIN",
}


def resolve_entity_tier1(text: str) -> Optional[str]:
    """Tier 1: Exact alias match (fastest, highest confidence)."""
    text_lower = text.lower().strip()
    return ENTITY_ALIASES.get(text_lower)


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
