"""Verification tests for FindSRM project documentation deliverables (docs/)."""
import os
import re


def test_architecture_ux_contributions_viva_and_summary_docs():
    required = [
        "docs/ARCHITECTURE.md",
        "docs/UX.md",
        "docs/CONTRIBUTIONS.md",
        "docs/VIVA.md",
        "docs/PROJECT_SUMMARY.md",
    ]
    for path in required:
        assert os.path.isfile(path), f"Missing doc: {path}"
        assert os.path.getsize(path) > 500, f"Doc too short: {path}"

    arch = open("docs/ARCHITECTURE.md", encoding="utf-8").read()
    mermaid_blocks = re.findall(r"```mermaid\b", arch)
    assert len(mermaid_blocks) >= 4, "Expected architecture, data-flow, sequence, and deployment diagrams"
    assert "sequenceDiagram" in arch

    ux = open("docs/UX.md", encoding="utf-8").read()
    assert "Persona 1" in ux and "Persona 2" in ux
    assert "docs/screenshots/desktop_chat.png" in ux or "screenshots/desktop_chat.png" in ux
    assert "System Usability Scale" in ux or "SUS" in ux
    assert "NOT YET RUN" in ux

    viva = open("docs/VIVA.md", encoding="utf-8").read()
    q_headings = re.findall(r"^###\s+\d+\.", viva, flags=re.MULTILINE)
    assert len(q_headings) >= 40, f"Expected 40 viva Q&As, found {len(q_headings)}"

    summary = open("docs/PROJECT_SUMMARY.md", encoding="utf-8").read()
    assert "Research Question" in summary
    assert "NOT YET VALIDATED against human scores" in summary


def test_mca_report_and_polished_readme():
    assert os.path.isfile("docs/REPORT.md")
    rep = open("docs/REPORT.md", encoding="utf-8").read()
    for section in (
        "Abstract",
        "Introduction",
        "Problem Statement",
        "Objectives",
        "Scope",
        "Literature Survey",
        "VERIFY CITATION",
        "System Requirements",
        "Architecture",
        "Data Description",
        "Methodology",
        "Implementation",
        "Test Plan",
        "Experiments and Results",
        "Failure Analysis",
        "UX Design and Evaluation",
        "Robustness Findings",
        "Limitations",
        "Ethics and Privacy",
        "Conclusion",
        "Future Work",
        "References",
        "[TO FILL:",
    ):
        assert section in rep, f"Missing section/marker in REPORT.md: {section}"

    readme = open("README.md", encoding="utf-8").read()
    for term in (
        "--port 8001",
        "docs/screenshots/desktop_chat.png",
        "Metric Definitions",
        "NOT YET VALIDATED against human scores",
        "gemini-3.5-flash-lite",
        "ci.yml/badge.svg",
    ):
        assert term in readme, f"Missing term in README.md: {term}"
