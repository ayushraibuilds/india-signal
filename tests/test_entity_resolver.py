"""
Unit tests for entity resolution — tests the alias table (Tier 1).
No LLM needed for these tests.
"""

import pytest
from api.services.entity_resolver import resolve_entity_tier1


# ─── English Aliases ──────────────────────────────

def test_exact_match_tcs():
    assert resolve_entity_tier1("tcs") == "TCS"

def test_exact_match_full_name():
    assert resolve_entity_tier1("tata consultancy") == "TCS"

def test_reliance():
    assert resolve_entity_tier1("reliance") == "RELIANCE"

def test_reliance_industries():
    assert resolve_entity_tier1("reliance industries") == "RELIANCE"

def test_jio():
    assert resolve_entity_tier1("jio") == "RELIANCE"

def test_jio_financial():
    assert resolve_entity_tier1("jio financial") == "JIOFIN"

def test_hdfc_bank():
    assert resolve_entity_tier1("hdfc bank") == "HDFCBANK"

def test_sbi():
    assert resolve_entity_tier1("sbi") == "SBIN"

def test_state_bank():
    assert resolve_entity_tier1("state bank") == "SBIN"

def test_infosys():
    assert resolve_entity_tier1("infosys") == "INFY"

def test_infy():
    assert resolve_entity_tier1("infy") == "INFY"

def test_airtel():
    assert resolve_entity_tier1("airtel") == "BHARTIARTL"

def test_lt():
    assert resolve_entity_tier1("l&t") == "LT"

def test_adani_enterprises():
    assert resolve_entity_tier1("adani enterprises") == "ADANIENT"


# ─── Hindi Aliases ────────────────────────────────

def test_hindi_reliance():
    assert resolve_entity_tier1("रिलायंस") == "RELIANCE"

def test_hindi_tata_motors():
    assert resolve_entity_tier1("टाटा मोटर्स") == "TATAMOTORS"

def test_hindi_tata_steel():
    assert resolve_entity_tier1("टाटा स्टील") == "TATASTEEL"

def test_hindi_infosys():
    assert resolve_entity_tier1("इंफोसिस") == "INFY"

def test_hindi_hdfc():
    assert resolve_entity_tier1("एचडीएफसी") == "HDFCBANK"

def test_hindi_sbi():
    assert resolve_entity_tier1("एसबीआई") == "SBIN"


# ─── Case Insensitivity ──────────────────────────

def test_uppercase():
    assert resolve_entity_tier1("TCS") == "TCS"

def test_mixed_case():
    assert resolve_entity_tier1("Reliance Industries") == "RELIANCE"


# ─── No Match ─────────────────────────────────────

def test_unknown_company():
    assert resolve_entity_tier1("random company xyz") is None

def test_empty_string():
    assert resolve_entity_tier1("") is None
