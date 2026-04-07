"""
BSE XBRL filing ingestion pipeline.
Fetches structured financial data from BSE India's public API.
"""

import httpx
import logging
from datetime import date, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

BSE_API_BASE = "https://api.bseindia.com/BseIndiaAPI/api"
BSE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    "Referer": "https://www.bseindia.com/",
    "Accept": "application/json",
}


async def fetch_quarterly_results(
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
) -> list[dict]:
    """
    Fetch quarterly financial results from BSE.
    Returns list of filing records with financial data.
    """
    if not from_date:
        from_date = date.today() - timedelta(days=7)
    if not to_date:
        to_date = date.today()

    url = f"{BSE_API_BASE}/AnnSubCategoryGetData/Quarterly Results/{from_date.strftime('%Y%m%d')}/{to_date.strftime('%Y%m%d')}"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=BSE_HEADERS, timeout=30.0)
            response.raise_for_status()
            data = response.json()
            filings = data.get("Table", [])
            logger.info(f"BSE XBRL: fetched {len(filings)} quarterly results")
            return filings
    except httpx.HTTPError as e:
        logger.error(f"BSE XBRL fetch failed: {e}")
        return []


async def fetch_corporate_announcements(
    from_date: Optional[date] = None,
) -> list[dict]:
    """Fetch corporate announcements (auditor changes, board meetings, etc.)."""
    if not from_date:
        from_date = date.today() - timedelta(days=1)

    url = f"{BSE_API_BASE}/AnnGetData?strCat=-1&strPrevDate={from_date.strftime('%Y%m%d')}&strScrip=&strSearch=P&strToDate={date.today().strftime('%Y%m%d')}&strType=C"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=BSE_HEADERS, timeout=30.0)
            response.raise_for_status()
            data = response.json()
            announcements = data.get("Table", [])
            logger.info(f"BSE: fetched {len(announcements)} announcements")
            return announcements
    except httpx.HTTPError as e:
        logger.error(f"BSE announcements fetch failed: {e}")
        return []


async def fetch_insider_trading_data() -> list[dict]:
    """Fetch promoter/insider shareholding changes from BSE."""
    url = f"{BSE_API_BASE}/PledgedData/w"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=BSE_HEADERS, timeout=30.0)
            response.raise_for_status()
            return response.json().get("Table", [])
    except httpx.HTTPError as e:
        logger.error(f"BSE insider data fetch failed: {e}")
        return []


async def fetch_bulk_deals(trade_date: Optional[date] = None) -> list[dict]:
    """Fetch bulk/block deal data from BSE."""
    if not trade_date:
        trade_date = date.today()

    url = f"{BSE_API_BASE}/BulkDeal/GetBulkDeals?ddlVal=&ddlVal1=&ddlVal2=&ddlVal3=&strDate={trade_date.strftime('%d/%m/%Y')}"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=BSE_HEADERS, timeout=30.0)
            response.raise_for_status()
            deals = response.json()
            logger.info(f"BSE: fetched {len(deals)} bulk deals")
            return deals if isinstance(deals, list) else []
    except httpx.HTTPError as e:
        logger.error(f"BSE bulk deals fetch failed: {e}")
        return []
