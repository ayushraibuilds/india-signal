-- IndiaSignal — Database Schema (Supabase)

-- Companies / Entity master
CREATE TABLE IF NOT EXISTS companies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nse_symbol VARCHAR(20) UNIQUE NOT NULL,
    bse_code VARCHAR(10),
    isin VARCHAR(12) UNIQUE,
    canonical_name VARCHAR(255) NOT NULL,
    aliases JSONB DEFAULT '[]',
    hindi_aliases JSONB DEFAULT '[]',
    sector VARCHAR(100),
    market_cap_cr DECIMAL(12, 2),
    is_nifty_500 BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Extracted events (raw from ingestion)
CREATE TABLE IF NOT EXISTS events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_symbol VARCHAR(20) NOT NULL REFERENCES companies(nse_symbol),
    event_type VARCHAR(30) NOT NULL,
    sentiment DECIMAL(3, 2) NOT NULL,
    magnitude VARCHAR(10) DEFAULT 'medium',
    summary TEXT NOT NULL,
    source_url TEXT,
    source_name VARCHAR(100),
    source_reliability DECIMAL(3, 2) DEFAULT 0.7,
    raw_text TEXT,
    event_date DATE DEFAULT CURRENT_DATE,
    extracted_at TIMESTAMPTZ DEFAULT NOW()
);

-- Scored signals (output of scoring engine)
CREATE TABLE IF NOT EXISTS signals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_symbol VARCHAR(20) NOT NULL REFERENCES companies(nse_symbol),
    company_name VARCHAR(255),
    signal_type VARCHAR(30) NOT NULL,
    direction VARCHAR(10) NOT NULL,
    score DECIMAL(4, 2) NOT NULL,
    confidence DECIMAL(3, 2) NOT NULL,
    evidence JSONB DEFAULT '[]',
    historical_accuracy DECIMAL(3, 2),
    explanation TEXT,
    signal_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create index for fast daily lookups
CREATE INDEX IF NOT EXISTS idx_signals_date ON signals(signal_date DESC);
CREATE INDEX IF NOT EXISTS idx_signals_symbol ON signals(company_symbol);
CREATE INDEX IF NOT EXISTS idx_events_date ON events(event_date DESC);

-- Backtest results
CREATE TABLE IF NOT EXISTS backtest_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    signal_type VARCHAR(30) NOT NULL,
    threshold DECIMAL(4, 2) NOT NULL,
    sample_size INTEGER NOT NULL,
    avg_5d_return DECIMAL(6, 4),
    avg_10d_return DECIMAL(6, 4),
    std_5d_return DECIMAL(6, 4),
    win_rate DECIMAL(3, 2),
    sharpe_ratio DECIMAL(4, 2),
    last_updated TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(signal_type, threshold)
);

-- Subscribers
CREATE TABLE IF NOT EXISTS subscribers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255),
    telegram_id VARCHAR(100),
    tier VARCHAR(20) DEFAULT 'free',
    watchlist JSONB DEFAULT '[]',
    max_watchlist INTEGER DEFAULT 10,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Signal performance tracking (did signal predict correctly?)
CREATE TABLE IF NOT EXISTS signal_outcomes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    signal_id UUID REFERENCES signals(id),
    company_symbol VARCHAR(20) NOT NULL,
    signal_date DATE NOT NULL,
    signal_score DECIMAL(4, 2),
    signal_direction VARCHAR(10),
    price_at_signal DECIMAL(10, 2),
    price_5d_later DECIMAL(10, 2),
    price_10d_later DECIMAL(10, 2),
    return_5d DECIMAL(6, 4),
    return_10d DECIMAL(6, 4),
    was_correct BOOLEAN,
    evaluated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_outcomes_symbol ON signal_outcomes(company_symbol);
CREATE INDEX IF NOT EXISTS idx_outcomes_correct ON signal_outcomes(was_correct);
