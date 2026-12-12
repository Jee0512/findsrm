"""Load documents, parse front-matter metadata, and build chunks."""
import glob
import os
import re

from .chunking import (
    Chunk,
    STRATEGIES,
    chunk_fixed,
    chunk_heading_aware,
    chunk_paragraph,
    chunk_sentence_window,
    strip_markdown_noise,
)

FRONT_MATTER_RE = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|\Z)", re.DOTALL)


def parse_front_matter(text):
    """Extract YAML-style key: value front-matter and return (metadata, body)."""
    m = FRONT_MATTER_RE.match(text)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        val = v.strip().strip('"').strip("'")
        meta[k.strip().lower()] = val
    return meta, text[m.end():]


def load_docs_with_meta(folder):
    """Load .md and .txt files as {filename: (meta_dict, body_text)}."""
    docs = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.md")) + glob.glob(os.path.join(folder, "*.txt"))):
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        meta, body = parse_front_matter(raw)
        docs[os.path.basename(path)] = (meta, body)
    return docs


def load_docs(folder):
    """Backward-compatible loader returning {filename: body_text}."""
    return {doc: body for doc, (_, body) in load_docs_with_meta(folder).items()}


REG_YEAR_RE = re.compile(
    r"(?:ACADEMIC\s+REGULATIONS[-\s]+|REGULATIONS\s+|Academic\s+Year\s*[:\-]?\s*|Academic\s+Calendar\s*)(20\d{2})",
    re.IGNORECASE,
)


def infer_batch_metadata(doc, meta, body):
    """Extract regulation_year and programme strictly from front-matter and document text."""
    head = f"{meta.get('title', '')}\n{body[:2500]}"
    reg_year = (meta.get("regulation_year") or meta.get("batch") or "").strip()
    if not reg_year:
        m = REG_YEAR_RE.search(head)
        if m:
            reg_year = m.group(1)
        else:
            title_yr = re.search(r"\b(20\d{2})\b", meta.get("title", ""))
            reg_year = title_yr.group(1) if title_yr else "All"

    programme = (meta.get("programme") or "").strip()
    if not programme:
        has_ug = bool(re.search(r"\bUG\b|undergraduate", head, re.IGNORECASE))
        has_pg = bool(re.search(r"\bPG\b|postgraduate", head, re.IGNORECASE))
        if re.search(r"\bM\.?C\.?A\.?\b|master\s+of\s+computer\s+applications", head, re.IGNORECASE) and not has_ug:
            programme = "MCA"
        elif has_ug and has_pg:
            programme = "UG/PG"
        elif re.search(r"\bB\.?\s*Tech\b", head, re.IGNORECASE):
            programme = "B.Tech"
        elif re.search(r"\bM\.?\s*Tech\b", head, re.IGNORECASE):
            programme = "M.Tech"
        elif has_pg:
            programme = "PG"
        elif has_ug:
            programme = "UG"
        else:
            programme = "All"

    return reg_year, programme


def build_chunks(folder, strategy="paragraph", include_samples=False, sample_folder="data/sample_docs", **kw):
    """Load official docs from folder (and optional sample_folder) and split with strategy."""
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown chunking strategy {strategy!r}; choose from {list(STRATEGIES)}")
    chunks = []
    for doc, (meta, body) in load_docs_with_meta(folder).items():
        reg_year, programme = infer_batch_metadata(doc, meta, body)
        meta_with_type = {
            **meta,
            "source_type": meta.get("source_type", "official"),
            "regulation_year": reg_year,
            "programme": programme,
        }
        chunks.extend(STRATEGIES[strategy](doc, body, meta=meta_with_type, **kw))
    if include_samples and sample_folder and os.path.isdir(sample_folder):
        for doc, (meta, body) in load_docs_with_meta(sample_folder).items():
            reg_year, programme = infer_batch_metadata(doc, meta, body)
            meta_with_type = {
                **meta,
                "source_type": "sample",
                "regulation_year": reg_year,
                "programme": programme,
            }
            chunks.extend(STRATEGIES[strategy](doc, body, meta=meta_with_type, **kw))
    return chunks


__all__ = [
    "Chunk",
    "STRATEGIES",
    "build_chunks",
    "chunk_fixed",
    "chunk_heading_aware",
    "chunk_paragraph",
    "chunk_sentence_window",
    "load_docs",
    "load_docs_with_meta",
    "parse_front_matter",
    "strip_markdown_noise",
]
