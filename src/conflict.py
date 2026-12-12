"""Conflict and document-freshness detection for FindSRM.

Identifies cross-document or cross-year disagreements on numeric rules/dates
and computes document age against a configurable STALE_DOC_DAYS threshold.
"""
from datetime import date, datetime
import os
import re

from .generate import _build_citation_record, strip_chunk_prefix
from .guard import sanitize_document_text
from .text import sentences, terms

WORD_NUMS = {
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
}

NUM_UNIT_RE = re.compile(
    r"\b(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)\s*"
    r"(?:%|percent|days?|weeks?|months?|years?|semesters?|marks?|credits?|hours?)\b"
    r"|\b\d{1,2}/\d{1,2}/\d{2,4}\b"
    r"|\b\d+(?:\.\d+)?%",
    re.IGNORECASE,
)


def extract_rule_values(sentence: str) -> list[str]:
    """Extract numeric/date quantities from a sentence in display order."""
    return [m.group(0).strip() for m in NUM_UNIT_RE.finditer(sentence or "")]


def _norm_value(val: str) -> str:
    t = val.lower().strip()
    for w, d in WORD_NUMS.items():
        t = re.sub(rf"\b{w}\b", d, t)
    t = re.sub(r"\s*percent\b", "%", t)
    t = re.sub(r"\s+%", "%", t)
    # Singularize common units for comparison
    t = re.sub(r"\b(days|weeks|months|years|semesters|marks|credits|hours)\b", lambda m: m.group(1)[:-1], t)
    return re.sub(r"\s+", " ", t).strip()


def _sentence_records(query: str, chunks) -> list[dict]:
    q_terms = set(terms(query))
    records = []
    for c_idx, c in enumerate(chunks):
        body, _ = sanitize_document_text(strip_chunk_prefix(c))
        for s in sentences(body):
            s_clean = re.sub(r"\s+", " ", s).strip()
            vals = extract_rule_values(s_clean)
            if not vals:
                continue
            s_terms = set(terms(s_clean))
            if q_terms and len(q_terms & s_terms) < 2:
                continue
            records.append(
                {
                    "chunk_idx": c_idx,
                    "chunk": c,
                    "sentence": s_clean,
                    "values": vals,
                    "norm_values": {_norm_value(v) for v in vals},
                    "terms": s_terms,
                }
            )
    return records


def detect_conflicts(query: str, chunks, min_jaccard: float = 0.25, min_shared_terms: int = 4) -> list[dict]:
    """Find sentences from different docs/years that cover the same rule with different values."""
    if not chunks or len(chunks) < 2:
        return []
    recs = _sentence_records(query, chunks)
    q_terms = set(terms(query))
    seen_pairs = set()
    conflicts = []

    for i in range(len(recs)):
        a = recs[i]
        for j in range(i + 1, len(recs)):
            b = recs[j]
            c1, c2 = a["chunk"], b["chunk"]
            y1 = getattr(c1, "regulation_year", "All")
            y2 = getattr(c2, "regulation_year", "All")
            different_source = c1.doc != c2.doc or (y1 != y2 and "All" not in (y1, y2))
            if not different_source:
                continue

            if a["norm_values"] == b["norm_values"]:
                continue
            # Require genuine overlap on the same rule/topic, not incidental query word overlap
            shared = a["terms"] & b["terms"]
            union = a["terms"] | b["terms"]
            jacc = len(shared) / max(1, len(union))
            non_query_shared = len(shared - q_terms)
            if len(shared) < min_shared_terms or jacc < min_jaccard or non_query_shared < 1:
                continue

            pair_key = tuple(sorted([(c1.doc, a["sentence"]), (c2.doc, b["sentence"])]))
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)

            conflicts.append(
                {
                    "summary": (
                        f"Sources differ on this rule ({c1.title or c1.doc} vs {c2.title or c2.doc}). "
                        "Verify which regulation applies."
                    ),
                    "overlap": round(jacc, 3),
                    "versions": [
                        {
                            "chunk_idx": a["chunk_idx"],
                            "chunk_id": c1.id,
                            "doc": c1.doc,
                            "title": c1.title or c1.doc,
                            "page": getattr(c1, "page", 1),
                            "url": c1.url,
                            "updated": c1.updated,
                            "regulation_year": y1,
                            "programme": getattr(c1, "programme", "All"),
                            "values": a["values"],
                            "sentence": a["sentence"],
                        },
                        {
                            "chunk_idx": b["chunk_idx"],
                            "chunk_id": c2.id,
                            "doc": c2.doc,
                            "title": c2.title or c2.doc,
                            "page": getattr(c2, "page", 1),
                            "url": c2.url,
                            "updated": c2.updated,
                            "regulation_year": y2,
                            "programme": getattr(c2, "programme", "All"),
                            "values": b["values"],
                            "sentence": b["sentence"],
                        },
                    ],
                }
            )
    conflicts.sort(key=lambda cf: -cf["overlap"])
    return conflicts


def build_conflict_answer(conflicts: list[dict], chunks) -> dict:
    """Format a neutral response surfacing both conflicting versions with [1] and [2] citations."""
    top = conflicts[0]
    v1, v2 = top["versions"][0], top["versions"][1]
    c1, c2 = chunks[v1["chunk_idx"]], chunks[v2["chunk_idx"]]
    d1 = f", updated {v1['updated']}" if v1.get("updated") else ""
    d2 = f", updated {v2['updated']}" if v2.get("updated") else ""
    answer = (
        "Sources differ on this rule — showing both versions:\n"
        f"• {v1['title']} (p.{v1['page']}{d1}): {v1['sentence']} [1]\n"
        f"• {v2['title']} (p.{v2['page']}{d2}): {v2['sentence']} [2]"
    )
    citations = [
        _build_citation_record(1, c1, v1["sentence"]),
        _build_citation_record(2, c2, v2["sentence"]),
    ]
    return {"answer": answer, "citations": citations}


def assess_freshness(chunks, stale_days: int | None = None, reference_date: date | None = None) -> dict:
    """Compute source age from front-matter `updated` dates and flag sources older than stale_days."""
    limit = int(os.getenv("STALE_DOC_DAYS", "180")) if stale_days is None else int(stale_days)
    ref = reference_date or date.today()

    seen = set()
    ages = []
    stale_sources = []
    dates_seen = []

    for c in chunks:
        upd = (getattr(c, "updated", "") or "").strip()
        key = (c.doc, c.title or c.doc, upd)
        if key in seen or not upd:
            continue
        seen.add(key)
        try:
            dt = datetime.strptime(upd[:10], "%Y-%m-%d").date()
        except ValueError:
            continue
        age_days = max(0, (ref - dt).days)
        ages.append(age_days)
        dates_seen.append(upd[:10])
        if age_days > limit:
            stale_sources.append(
                {
                    "doc": c.doc,
                    "title": c.title or c.doc,
                    "updated": upd[:10],
                    "age_days": age_days,
                }
            )

    latest_updated = max(dates_seen) if dates_seen else ""
    oldest_updated = min(dates_seen) if dates_seen else ""
    max_age = max(ages) if ages else 0
    is_stale = len(stale_sources) > 0
    warning = ""
    if is_stale:
        first = stale_sources[0]
        warning = (
            f"Stale source warning: '{first['title']}' was last updated {first['updated']} "
            f"({first['age_days']} days ago, exceeds {limit}-day limit). Confirm with the official office."
        )

    return {
        "latest_updated": latest_updated,
        "oldest_updated": oldest_updated,
        "max_age_days": max_age,
        "stale_limit_days": limit,
        "is_stale": is_stale,
        "stale_sources": stale_sources,
        "warning": warning,
    }
