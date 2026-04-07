"""API routes for subscriber management."""

from fastapi import APIRouter
from api.models.schemas import Subscriber, SubscriberTier

router = APIRouter()


@router.post("/")
async def create_subscriber(email: str = None, telegram_id: str = None):
    """Register a new subscriber (free tier)."""
    return {"message": "TODO: Create subscriber", "tier": SubscriberTier.FREE}


@router.get("/{subscriber_id}/watchlist")
async def get_watchlist(subscriber_id: str):
    """Get subscriber's watchlist."""
    return {"watchlist": [], "max": 10}


@router.put("/{subscriber_id}/watchlist")
async def update_watchlist(subscriber_id: str, symbols: list[str] = []):
    """Update subscriber's watchlist."""
    return {"watchlist": symbols, "max": 10}
