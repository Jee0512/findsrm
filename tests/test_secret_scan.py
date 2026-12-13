"""Tests for scripts/secret_scan.py git-history secret and raw-PDF scanner."""
from scripts.secret_scan import scan_text_for_secrets


def test_secret_scanner_detects_keys_and_passes_clean_text():
    fake_gemini = "AIza" + "SyDummyKeyExample1234567890abcd"
    hits = scan_text_for_secrets(f"GEMINI_API_KEY={fake_gemini}\n")
    assert len(hits) >= 1
    assert fake_gemini not in str(hits)  # Never leaks matched token

    clean_hits = scan_text_for_secrets("GEMINI_API_KEY=\nLLM_PROVIDER=none\n")
    assert clean_hits == []
