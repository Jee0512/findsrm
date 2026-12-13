"""Tests for scripts/lighthouse_audit.py parser and artifact generation."""
import json

from scripts.lighthouse_audit import parse_lighthouse_report, write_lighthouse_artifacts


def test_parse_and_write_lighthouse_report(tmp_path):
    raw_report = {
        "lighthouseVersion": "12.0.0",
        "categories": {
            "performance": {"score": 0.94, "title": "Performance"},
            "accessibility": {"score": 0.98, "title": "Accessibility"},
            "best-practices": {"score": 0.96, "title": "Best Practices"},
            "seo": {"score": 0.91, "title": "SEO"},
        },
        "audits": {
            "first-contentful-paint": {"displayValue": "0.8 s", "numericValue": 800},
            "largest-contentful-paint": {"displayValue": "1.2 s", "numericValue": 1200},
            "cumulative-layout-shift": {"displayValue": "0.00", "numericValue": 0.0},
        },
    }
    parsed = parse_lighthouse_report(raw_report, url="http://127.0.0.1:8001", form_factor="mobile")
    assert parsed["status"] == "REAL (measured)"
    assert parsed["categories"]["accessibility"] == 0.98
    assert parsed["metrics"]["first-contentful-paint"] == "0.8 s"

    write_lighthouse_artifacts(parsed, out_dir=str(tmp_path))
    assert (tmp_path / "lighthouse.json").exists()
    assert (tmp_path / "lighthouse.md").exists()
    md = (tmp_path / "lighthouse.md").read_text(encoding="utf-8")
    assert "98 / 100" in md
