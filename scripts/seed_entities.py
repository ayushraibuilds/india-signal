"""
Nifty 500 entity seed script.
Populates the entity resolution alias table with Indian company data.

Usage:
    python -m scripts.seed_entities

Sources:
    - NSE Nifty 500 constituent list
    - Hindi business news common aliases
"""

import json
import asyncio
import logging

logger = logging.getLogger(__name__)

# ─── Nifty 50 + Next 50 + Key companies with Hindi aliases ───────
ENTITY_SEED_DATA = [
    # Format: (NSE Symbol, [English aliases], [Hindi aliases])

    # === Nifty 50 ===
    ("RELIANCE", ["reliance", "reliance industries", "ril", "jio", "mukesh ambani"], ["रिलायंस", "रिलायंस इंडस्ट्रीज", "जियो", "मुकेश अंबानी"]),
    ("TCS", ["tcs", "tata consultancy", "tata consultancy services"], ["टीसीएस", "टाटा कंसल्टेंसी"]),
    ("HDFCBANK", ["hdfc bank", "hdfc", "hdfcb"], ["एचडीएफसी बैंक", "एचडीएफसी"]),
    ("ICICIBANK", ["icici bank", "icici"], ["आईसीआईसीआई बैंक", "आईसीआईसीआई"]),
    ("INFY", ["infosys", "infy"], ["इंफोसिस", "इन्फोसिस"]),
    ("HINDUNILVR", ["hul", "hindustan unilever", "hindu unilever"], ["एचयूएल", "हिंदुस्तान यूनिलीवर"]),
    ("SBIN", ["sbi", "state bank", "state bank of india"], ["एसबीआई", "स्टेट बैंक"]),
    ("BHARTIARTL", ["airtel", "bharti airtel", "bharti"], ["एयरटेल", "भारती एयरटेल"]),
    ("ITC", ["itc", "itc limited"], ["आईटीसी"]),
    ("KOTAKBANK", ["kotak", "kotak mahindra", "kotak mahindra bank"], ["कोटक", "कोटक महिंद्रा"]),
    ("LT", ["l&t", "larsen", "larsen & toubro", "larsen toubro"], ["एल एंड टी", "लार्सन"]),
    ("AXISBANK", ["axis bank", "axis"], ["एक्सिस बैंक"]),
    ("BAJFINANCE", ["bajaj finance", "bajaj fin"], ["बजाज फाइनेंस"]),
    ("BAJFINSV", ["bajaj finserv"], ["बजाज फिनसर्व"]),
    ("ASIANPAINT", ["asian paints", "asian paint"], ["एशियन पेंट्स"]),
    ("MARUTI", ["maruti", "maruti suzuki"], ["मारूति", "मारूति सुजुकी"]),
    ("TATAMOTORS", ["tata motors", "tata motor"], ["टाटा मोटर्स"]),
    ("SUNPHARMA", ["sun pharma", "sun pharmaceutical"], ["सन फार्मा"]),
    ("TITAN", ["titan", "titan company"], ["टाइटन"]),
    ("WIPRO", ["wipro"], ["विप्रो"]),
    ("HCLTECH", ["hcl tech", "hcl technologies", "hcl"], ["एचसीएल टेक"]),
    ("ULTRACEMCO", ["ultratech", "ultratech cement"], ["अल्ट्राटेक सीमेंट"]),
    ("NESTLEIND", ["nestle", "nestle india"], ["नेस्ले"]),
    ("NTPC", ["ntpc"], ["एनटीपीसी"]),
    ("POWERGRID", ["power grid", "pgcil"], ["पावर ग्रिड"]),
    ("ADANIENT", ["adani enterprises", "adani ent"], ["अडानी एंटरप्राइजेज", "अदानी"]),
    ("ADANIPORTS", ["adani ports", "apsez"], ["अडानी पोर्ट्स"]),
    ("ONGC", ["ongc"], ["ओएनजीसी"]),
    ("COALINDIA", ["coal india", "cil"], ["कोल इंडिया"]),
    ("BPCL", ["bpcl", "bharat petroleum"], ["बीपीसीएल", "भारत पेट्रोलियम"]),
    ("IOC", ["ioc", "indian oil", "indian oil corporation"], ["आईओसी", "इंडियन ऑयल"]),
    ("JSWSTEEL", ["jsw steel", "jsw"], ["जेएसडब्ल्यू स्टील"]),
    ("TATASTEEL", ["tata steel"], ["टाटा स्टील"]),
    ("HINDALCO", ["hindalco", "hindalco industries"], ["हिंडालको"]),
    ("TECHM", ["tech mahindra", "tech m"], ["टेक महिंद्रा"]),
    ("DRREDDY", ["dr reddys", "dr reddy", "dr reddy's"], ["डॉ रेड्डी"]),
    ("CIPLA", ["cipla"], ["सिप्ला"]),
    ("HEROMOTOCO", ["hero motocorp", "hero", "hero honda"], ["हीरो मोटोकॉर्प", "हीरो"]),
    ("EICHERMOT", ["eicher", "eicher motors", "royal enfield"], ["आयशर मोटर्स", "रॉयल एनफील्ड"]),
    ("DIVISLAB", ["divis lab", "divis laboratories"], ["डिवीज लैब"]),
    ("APOLLOHOSP", ["apollo hospitals", "apollo"], ["अपोलो"]),
    ("SBILIFE", ["sbi life", "sbi life insurance"], ["एसबीआई लाइफ"]),
    ("HDFCLIFE", ["hdfc life", "hdfc life insurance"], ["एचडीएफसी लाइफ"]),
    ("GRASIM", ["grasim", "grasim industries"], ["ग्रासिम"]),
    ("BAJAJ_AUTO", ["bajaj auto"], ["बजाज ऑटो"]),
    ("M_M", ["m&m", "mahindra", "mahindra & mahindra"], ["महिंद्रा", "महिंद्रा एंड महिंद्रा"]),
    ("INDUSINDBK", ["indusind bank", "indusind"], ["इंडसइंड बैंक"]),
    ("BRITANNIA", ["britannia"], ["ब्रिटानिया"]),
    ("TATACONSUM", ["tata consumer", "tata consumer products", "tata tea"], ["टाटा कंज्यूमर"]),

    # === Nifty Next 50 & Key Stocks ===
    ("JIOFIN", ["jio financial", "jio fin", "jfs"], ["जियो फाइनेंशियल"]),
    ("VEDL", ["vedanta", "vedl"], ["वेदांता"]),
    ("BANKBARODA", ["bank of baroda", "bob"], ["बैंक ऑफ बड़ौदा"]),
    ("PNB", ["pnb", "punjab national bank"], ["पीएनबी", "पंजाब नेशनल बैंक"]),
    ("CANBK", ["canara bank"], ["केनरा बैंक"]),
    ("IDBI", ["idbi", "idbi bank"], ["आईडीबीआई"]),
    ("YESBANK", ["yes bank"], ["यस बैंक"]),
    ("IRCTC", ["irctc"], ["आईआरसीटीसी"]),
    ("ZOMATO", ["zomato"], ["जोमैटो"]),
    ("PAYTM", ["paytm", "one97"], ["पेटीएम"]),
    ("NYKAA", ["nykaa", "fsn e-commerce"], ["नायका"]),
    ("POLICYBZR", ["policybazaar", "pb fintech"], ["पॉलिसीबाजार"]),
    ("DELHIVERY", ["delhivery"], ["डेल्हीवरी"]),
    ("LICI", ["lic", "lic of india", "life insurance corporation"], ["एलआईसी", "जीवन बीमा निगम"]),
    ("HAL", ["hal", "hindustan aeronautics"], ["एचएएल", "हिंदुस्तान एयरोनॉटिक्स"]),
    ("BEL", ["bel", "bharat electronics"], ["बीईएल", "भारत इलेक्ट्रॉनिक्स"]),
    ("IRFC", ["irfc", "indian railway finance"], ["आईआरएफसी"]),
    ("TRENT", ["trent", "trent limited", "westside", "zudio"], ["ट्रेंट", "वेस्टसाइड", "जूडियो"]),
    ("ABB", ["abb", "abb india"], ["एबीबी"]),
    ("SIEMENS", ["siemens"], ["सीमेंस"]),
    ("HAVELLS", ["havells", "havells india"], ["हैवेल्स"]),
    ("PIDILITIND", ["pidilite", "pidilite industries", "fevicol"], ["पिडिलाइट", "फेविकोल"]),
    ("GODREJCP", ["godrej consumer", "godrej"], ["गोदरेज"]),
    ("DABUR", ["dabur", "dabur india"], ["डाबर"]),
    ("MARICO", ["marico", "parachute"], ["मैरिको"]),
    ("COLPAL", ["colgate", "colgate palmolive"], ["कोलगेट"]),
    ("PAGEIND", ["page industries", "jockey india"], ["पेज इंडस्ट्रीज"]),
    ("Dixon", ["dixon", "dixon technologies"], ["डिक्सन"]),
    ("TATAELXSI", ["tata elxsi"], ["टाटा एल्क्सी"]),
    ("LTIM", ["lt mindtree", "ltim"], ["एलटी माइंडट्री"]),
    ("MPHASIS", ["mphasis"], ["एमफैसिस"]),
    ("PERSISTENT", ["persistent systems", "persistent"], ["पर्सिस्टेंट"]),
    ("COFORGE", ["coforge"], ["कोफोर्ज"]),
    ("CDSL", ["cdsl"], ["सीडीएसएल"]),
    ("BSE", ["bse", "bombay stock exchange"], ["बीएसई", "बम्बई स्टॉक एक्सचेंज"]),

    # === Key Sector Stocks ===
    ("ADANIGREEN", ["adani green", "adani green energy"], ["अडानी ग्रीन"]),
    ("ADANIPOWER", ["adani power"], ["अडानी पावर"]),
    ("TATAPOWER", ["tata power"], ["टाटा पावर"]),
    ("NHPC", ["nhpc"], ["एनएचपीसी"]),
    ("RECLTD", ["rec", "rec limited"], ["आरईसी"]),
    ("PFC", ["pfc", "power finance corporation"], ["पीएफसी"]),
    ("MOTHERSON", ["motherson", "samvardhana motherson"], ["मदरसन"]),
    ("BHARATFORG", ["bharat forge"], ["भारत फोर्ज"]),
    ("BOSCHLTD", ["bosch"], ["बॉश"]),
    ("MAXHEALTH", ["max healthcare", "max health"], ["मैक्स हेल्थ"]),
    ("FORTIS", ["fortis", "fortis healthcare"], ["फोर्टिस"]),
    ("JUBLFOOD", ["jubilant foodworks", "dominos india"], ["जुबिलेंट", "डोमिनोज"]),
    ("DMART", ["dmart", "avenue supermarts"], ["डीमार्ट"]),
    ("TATACOMM", ["tata communications", "tata comm"], ["टाटा कम्युनिकेशंस"]),
    ("INDIGO", ["indigo", "interglobe aviation"], ["इंडिगो"]),
]


def build_alias_table() -> dict:
    """Build the master alias → symbol lookup table."""
    alias_table = {}
    for symbol, en_aliases, hi_aliases in ENTITY_SEED_DATA:
        # Add the symbol itself
        alias_table[symbol.lower()] = symbol

        # Add English aliases
        for alias in en_aliases:
            alias_table[alias.lower()] = symbol

        # Add Hindi aliases
        for alias in hi_aliases:
            alias_table[alias] = symbol

    return alias_table


async def seed_entities_to_supabase():
    """Seed the company_master table in Supabase."""
    try:
        import sys
        sys.path.insert(0, ".")
        from api.utils.database import get_supabase

        db = get_supabase()
        if not db:
            logger.error("Supabase not configured")
            return

        records = []
        for symbol, en_aliases, hi_aliases in ENTITY_SEED_DATA:
            records.append({
                "symbol": symbol,
                "english_aliases": en_aliases,
                "hindi_aliases": hi_aliases,
                "sector": "",  # TODO: Add sector data
                "is_active": True,
            })

        # Upsert in batches of 50
        for i in range(0, len(records), 50):
            batch = records[i:i+50]
            db.table("company_master").upsert(batch, on_conflict="symbol").execute()
            logger.info(f"Seeded batch {i//50 + 1}: {len(batch)} companies")

        logger.info(f"✅ Seeded {len(records)} companies total")

    except Exception as e:
        logger.error(f"Entity seeding failed: {e}")


def print_stats():
    """Print alias table statistics."""
    table = build_alias_table()
    symbols = set(table.values())
    print(f"✅ Entity alias table built:")
    print(f"   Companies: {len(symbols)}")
    print(f"   Total aliases: {len(table)}")
    print(f"   Avg aliases/company: {len(table)/len(symbols):.1f}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print_stats()

    # If Supabase is configured, seed there too
    import sys
    if "--seed-db" in sys.argv:
        asyncio.run(seed_entities_to_supabase())
