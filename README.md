# IndiaSignal 📊🇮🇳

AI-powered quantitative signal generator for Indian equity markets. Extracts investment signals from BSE filings, Hindi business news, and insider activity data — sources that Bloomberg terminals miss.

## The Edge

| Signal Source | Why It's Unique |
|--------------|-----------------|
| Hindi business news | Regional dealer/distributor signals that English NLP misses entirely |
| BSE XBRL Notes to Accounts | Related-party transactions, auditor qualifications — rarely parsed systematically |
| Management tone analysis | Linguistic confidence scoring from earnings call transcripts |
| Promoter pledge trends | Acceleration patterns, not just current percentages |

## Architecture

```
BSE XBRL API ──┐
NSE RSS feeds ──┤
Hindi scrapers ─┤→ Entity Resolution → Signal Extraction → Signal Scoring → Delivery
Insider data ───┤                                                              ↓
Earnings calls ─┘                                               Telegram Bot (free)
```

## Tech Stack (₹0/mo)

| Component | Technology | Cost |
|-----------|-----------|------|
| API | FastAPI | Free |
| LLM | Groq (Llama 3.3 70B) / Gemini 2.0 Flash | Free tier |
| Database | Supabase (Postgres) | Free tier |
| Scheduler | APScheduler (in-process) | Free |
| Delivery | Telegram Bot | Free |
| Data Sources | BSE/NSE public APIs | Free |

## Quick Start

```bash
cd india-signal
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Fill in keys

# Run
uvicorn api.main:app --reload --port 8002
```

## Key Files

- `api/ingestion/` — Data ingestion pipelines (BSE, NSE, Hindi news)
- `api/analysis/extraction.py` — LLM-powered event extraction
- `api/analysis/scoring.py` — Signal scoring engine (-10 to +10)
- `api/services/entity_resolver.py` — 3-tier Hindi entity resolution
- `api/services/delivery.py` — Telegram daily digest at 6:30 PM IST

## Legal

This product provides quantitative data analysis derived from public BSE/NSE filings and news.
It does NOT constitute investment advice. See full disclaimer in app.

## License

MIT
