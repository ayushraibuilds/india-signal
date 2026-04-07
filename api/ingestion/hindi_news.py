"""
Hindi business news scraper.
Extracts articles from Hindi financial media for sentiment and event extraction.
"""

import httpx
import logging
from bs4 import BeautifulSoup
from datetime import date
from typing import Optional

logger = logging.getLogger(__name__)

# Target Hindi news sources ranked by credibility
HINDI_SOURCES = [
    {
        "name": "Navbharat Times Business",
        "url": "https://navbharattimes.indiatimes.com/business",
        "credibility": 0.85,
        "selector": "div.listing_page a",
    },
    {
        "name": "Economic Times Hindi",
        "url": "https://economictimes.indiatimes.com/hindi/markets",
        "credibility": 0.90,
        "selector": "div.eachStory a",
    },
    {
        "name": "Zee Business Hindi",
        "url": "https://www.zeebiz.com/hindi/markets",
        "credibility": 0.80,
        "selector": "div.article-list a",
    },
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept-Language": "hi-IN,hi;q=0.9,en;q=0.8",
}


async def scrape_hindi_articles(max_per_source: int = 20) -> list[dict]:
    """
    Scrape latest Hindi business news articles.
    Returns list of {title, url, source, credibility, text}
    """
    all_articles = []

    async with httpx.AsyncClient(follow_redirects=True) as client:
        for source in HINDI_SOURCES:
            try:
                response = await client.get(
                    source["url"], headers=HEADERS, timeout=15.0,
                )
                if response.status_code != 200:
                    logger.warning(f"Failed to fetch {source['name']}: {response.status_code}")
                    continue

                soup = BeautifulSoup(response.text, "lxml")
                links = soup.select(source["selector"])[:max_per_source]

                for link in links:
                    href = link.get("href", "")
                    title = link.get_text(strip=True)

                    if not title or len(title) < 10:
                        continue

                    # Make URL absolute
                    if href.startswith("/"):
                        from urllib.parse import urlparse
                        parsed = urlparse(source["url"])
                        href = f"{parsed.scheme}://{parsed.netloc}{href}"

                    all_articles.append({
                        "title": title,
                        "url": href,
                        "source": source["name"],
                        "credibility": source["credibility"],
                        "text": "",  # Will be filled by article fetch
                        "date": date.today().isoformat(),
                    })

                logger.info(f"Scraped {len(links)} articles from {source['name']}")

            except Exception as e:
                logger.error(f"Scraping {source['name']} failed: {e}")
                continue

    return all_articles


async def fetch_article_text(url: str) -> Optional[str]:
    """Fetch full article text from a URL."""
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            response = await client.get(url, headers=HEADERS, timeout=10.0)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "lxml")

            # Remove script/style
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()

            # Try common article containers
            for selector in ["article", ".article-body", ".story-content", ".article_content", "main"]:
                content = soup.select_one(selector)
                if content:
                    text = content.get_text(separator="\n", strip=True)
                    if len(text) > 100:
                        return text[:3000]  # Cap to manage token costs

            # Fallback: body text
            text = soup.get_text(separator="\n", strip=True)
            return text[:3000] if len(text) > 100 else None

    except Exception as e:
        logger.error(f"Article fetch failed for {url}: {e}")
        return None
