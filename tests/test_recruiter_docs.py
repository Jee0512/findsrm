"""Tests for Part 3 Recruiter Documentation: README, ONE_PAGER, CV_BULLETS, DEMO_SCRIPT, DEPLOY_CHECKLIST."""
import os


def test_readme_v1_1_recruiter_rewrite():
    text = open("README.md", encoding="utf-8").read()
    assert "[LIVE DEMO LINK]" in text
    assert "What I learned" in text
    assert "What CI Covers" in text
    assert "What CI Cannot Cover" in text
    assert "Jee0512/findsrm/actions/workflows/ci.yml" in text
    assert "--port 8001" in text
    assert "NOT YET RUN" in text
    assert "NOT YET VALIDATED against human scores" in text
    assert "desktop_compare.png" in text
    assert "desktop_why_answer.png" in text
    assert "mermaid" in text.lower() or "architecture" in text.lower()


def test_one_pager_and_cv_bullets_honesty():
    one_pager = open("docs/ONE_PAGER.md", encoding="utf-8").read()
    for heading in ("Problem", "Method", "Key Results", "Key Findings", "Limitations", "Next Steps"):
        assert heading.lower() in one_pager.lower()
    assert "NOT YET VALIDATED against human scores" in one_pager
    assert "0.11" in one_pager and "0.78" in one_pager
    assert "82.1%" in one_pager

    cv = open("docs/CV_BULLETS.md", encoding="utf-8").read()
    assert "n=86" in cv or "n = 86" in cv
    assert "n=71" in cv or "n = 71" in cv
    assert "n=22" in cv or "n = 22" in cv
    assert "n=43" in cv or "n = 43" in cv
    assert "NOT YET VALIDATED" in cv


def test_demo_script_and_deploy_checklist():
    demo = open("docs/DEMO_SCRIPT.md", encoding="utf-8").read()
    assert "2-Minute" in demo or "2-minute" in demo
    assert "5-Minute" in demo or "5-minute" in demo
    assert "--port 8001" in demo
    assert "cafeteria" in demo.lower() or "hostel" in demo.lower() or "out-of-scope" in demo.lower()
    assert "10 Panel" in demo or "Q10" in demo

    deploy = open("docs/DEPLOY_CHECKLIST.md", encoding="utf-8").read()
    assert os.path.isfile("docs/DEPLOY_CHECKLIST.md")
    assert "Hugging Face Spaces" in deploy
    assert "Render" in deploy
    assert "data/raw_docs" in deploy
    assert "copyright" in deploy.lower() or "licens" in deploy.lower()
