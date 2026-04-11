"""
Telegram-based signal delivery (free).
Sends daily digest to subscribers via Telegram bot.
Compatible with python-telegram-bot v22.x
"""

import logging
from api.config import get_settings
from api.models.schemas import Signal, SignalDirection

logger = logging.getLogger(__name__)


async def deliver_daily_digest():
    """Send daily signal digest at 6:30 PM IST via Telegram."""
    settings = get_settings()
    if not settings.telegram_bot_token:
        logger.warning("Telegram bot token not configured — skipping delivery")
        return

    # TODO: Fetch today's signals from Supabase
    signals = []

    if not signals:
        logger.info("No signals to deliver today")
        return

    message = format_digest(signals)

    try:
        from telegram import Bot
        bot = Bot(token=settings.telegram_bot_token)
        async with bot:
            await bot.send_message(
                chat_id=settings.telegram_channel_id,
                text=message,
                parse_mode="Markdown",
            )
        logger.info(f"Delivered {len(signals)} signals to Telegram")
    except Exception as e:
        logger.error(f"Telegram delivery failed: {e}")


def format_digest(signals: list) -> str:
    """Format signals into a Telegram-friendly message."""
    lines = [
        "📊 *IndiaSignal Daily Digest*",
        f"_{len(signals)} signals detected today_\n",
    ]

    # Sort by absolute score (strongest first)
    sorted_signals = sorted(signals, key=lambda s: abs(s.score), reverse=True)

    for s in sorted_signals[:10]:
        emoji = "🟢" if s.direction == SignalDirection.BULLISH else "🔴" if s.direction == SignalDirection.BEARISH else "⚪"
        lines.append(
            f"{emoji} *{s.company_symbol}* | {s.score:+.1f}/10 | {s.signal_type.value.replace('_', ' ').title()}"
        )
        if s.evidence:
            top_evidence = s.evidence[0]
            lines.append(f"   ↳ _{top_evidence.get('summary', '')}_")
        lines.append("")

    lines.append("⚠️ _Data analysis only. Not investment advice._")
    lines.append("🔗 [Full dashboard](https://india-signal.vercel.app)")

    return "\n".join(lines)
