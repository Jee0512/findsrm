"""Chunking strategies for FindSRM.

Every strategy returns Chunk objects carrying full provenance metadata:
doc, page, section_heading, title, url, topic, and updated.
"""
from dataclasses import dataclass
import re

from .text import sentences

PAGE_MARKER_RE = re.compile(r"<!--\s*page:\s*(\d+)\s*-->")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


@dataclass
class Chunk:
    id: str
    doc: str
    text: str
    title: str = ""
    url: str = ""
    topic: str = ""
    updated: str = ""
    page: int = 1
    section_heading: str = ""
    source_type: str = "official"
    regulation_year: str = "All"
    programme: str = "All"


def strip_markdown_noise(text):
    """Remove markdown formatting syntax while keeping readable prose."""
    # Replace markdown links [label](url) with label
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # Remove heading hashes at line starts
    text = re.sub(r"(?m)^#{1,6}\s+", "", text)
    # Remove bold/italic/code wrappers
    text = re.sub(r"(\*\*|__|\*|_|`)", "", text)
    # Remove leading bullet/list markers
    text = re.sub(r"(?m)^\s*[-*•]\s+", "", text)
    # Remove page markers if any remain
    text = PAGE_MARKER_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _meta_fields(doc, meta, fallback_title=""):
    m = meta or {}
    return dict(
        title=m.get("title") or fallback_title or doc,
        url=m.get("url", ""),
        topic=m.get("topic", ""),
        updated=m.get("updated", ""),
        source_type=m.get("source_type", "official"),
        regulation_year=m.get("regulation_year", "All"),
        programme=m.get("programme", "All"),
    )


def _split_pages(text):
    """Split text into [(page_num, page_text), ...] using <!-- page: N --> markers."""
    parts = PAGE_MARKER_RE.split(text)
    if len(parts) == 1:
        return [(1, text)]
    pages = []
    # parts[0] is text before first marker (if any), then alternating (page_num, body)
    if parts[0].strip():
        pages.append((1, parts[0]))
    for i in range(1, len(parts), 2):
        pnum = int(parts[i])
        body = parts[i + 1] if i + 1 < len(parts) else ""
        if body.strip():
            pages.append((pnum, body))
    return pages or [(1, text)]


def _extract_doc_title(text, fallback=""):
    for line in text.splitlines():
        m = HEADING_RE.match(line.strip())
        if m:
            return strip_markdown_noise(m.group(2))
    return fallback


def chunk_fixed(doc, text, size=60, overlap=15, meta=None, **_):
    """Fixed word windows per page; preserves section heading and strips markdown noise."""
    doc_title = _extract_doc_title(text, fallback=doc)
    fields = _meta_fields(doc, meta, fallback_title=doc_title)
    out, n = [], 0
    step = max(1, size - overlap)
    for page_num, page_text in _split_pages(text):
        clean = strip_markdown_noise(page_text)
        words = clean.split()
        i = 0
        while i < len(words):
            window_text = " ".join(words[i : i + size]).strip()
            if window_text:
                out.append(
                    Chunk(
                        f"{doc}#{n}",
                        doc,
                        window_text,
                        page=page_num,
                        section_heading=fields["title"],
                        **fields,
                    )
                )
                n += 1
            if i + size >= len(words):
                break
            i += step
    return out


def _pack_sentences_to_word_limit(text, max_words):
    """Split a long paragraph into sentence-aligned segments capped near max_words."""
    words = text.split()
    if not max_words or len(words) <= max_words:
        return [text]
    segs = []
    cur = []
    cur_len = 0
    for sent in sentences(text):
        sw = sent.split()
        if len(sw) > max_words:
            if cur:
                segs.append(" ".join(cur))
                cur, cur_len = [], 0
            for i in range(0, len(sw), max_words):
                segs.append(" ".join(sw[i : i + max_words]))
            continue
        if cur and cur_len + len(sw) > max_words:
            segs.append(" ".join(cur))
            cur, cur_len = list(sw), len(sw)
        else:
            cur.extend(sw)
            cur_len += len(sw)
    if cur:
        segs.append(" ".join(cur))
    return segs or [text]


def chunk_paragraph(doc, text, max_words=None, include_prefix=True, meta=None, **_):
    """Paragraph-based chunking; optional max_words cap prevents dense-encoder truncation."""
    doc_title = _extract_doc_title(text, fallback=doc)
    fields = _meta_fields(doc, meta, fallback_title=doc_title)
    out, n = [], 0
    current_section = fields["title"]

    for page_num, page_text in _split_pages(text):
        blocks = [b.strip() for b in page_text.split("\n\n") if b.strip()]
        for b in blocks:
            m = HEADING_RE.match(b)
            if m:
                current_section = strip_markdown_noise(m.group(2))
                continue
            clean_body = strip_markdown_noise(b)
            if not clean_body:
                continue
            prefix = (current_section or fields["title"]) if include_prefix else ""
            prefix_words = len(prefix.split()) + 1 if prefix else 0
            body_budget = max(40, int(max_words) - prefix_words) if max_words else None
            for part in _pack_sentences_to_word_limit(clean_body, body_budget):
                chunk_text = f"{prefix}: {part}" if prefix else part
                out.append(
                    Chunk(
                        f"{doc}#{n}",
                        doc,
                        chunk_text,
                        page=page_num,
                        section_heading=current_section or fields["title"],
                        **fields,
                    )
                )
                n += 1
    return out


def chunk_sentence_window(doc, text, window=3, overlap=1, meta=None, **_):
    """Sliding sentence window (e.g. 3 sentences with 1-sentence overlap)."""
    doc_title = _extract_doc_title(text, fallback=doc)
    fields = _meta_fields(doc, meta, fallback_title=doc_title)
    out, n = [], 0
    step = max(1, window - overlap)
    current_section = fields["title"]

    for page_num, page_text in _split_pages(text):
        # Collect sentences while tracking headings
        page_sents = []
        for b in [x.strip() for x in page_text.split("\n\n") if x.strip()]:
            m = HEADING_RE.match(b)
            if m:
                current_section = strip_markdown_noise(m.group(2))
                continue
            clean_b = strip_markdown_noise(b)
            for s in sentences(clean_b):
                if s:
                    page_sents.append((current_section, s))

        if not page_sents:
            continue
        i = 0
        while i < len(page_sents):
            win = page_sents[i : i + window]
            sec = win[0][0]
            body = " ".join(s for _, s in win).strip()
            if body:
                chunk_text = f"{sec}: {body}" if sec else body
                out.append(
                    Chunk(
                        f"{doc}#{n}",
                        doc,
                        chunk_text,
                        page=page_num,
                        section_heading=sec,
                        **fields,
                    )
                )
                n += 1
            if i + window >= len(page_sents):
                break
            i += step
    return out


def chunk_heading_aware(doc, text, max_words=120, overlap=20, meta=None, **_):
    """Group paragraphs under each markdown heading; split oversized sections with overlap."""
    doc_title = _extract_doc_title(text, fallback=doc)
    fields = _meta_fields(doc, meta, fallback_title=doc_title)
    sections = []
    current_section = fields["title"]
    buf = []
    buf_page = 1

    for page_num, page_text in _split_pages(text):
        for b in [x.strip() for x in page_text.split("\n\n") if x.strip()]:
            m = HEADING_RE.match(b)
            if m:
                if buf:
                    sections.append((current_section, buf_page, " ".join(buf)))
                    buf = []
                current_section = strip_markdown_noise(m.group(2))
                buf_page = page_num
                continue
            clean_b = strip_markdown_noise(b)
            if clean_b:
                if not buf:
                    buf_page = page_num
                buf.append(clean_b)
    if buf:
        sections.append((current_section, buf_page, " ".join(buf)))

    out, n = [], 0
    step = max(1, max_words - overlap)
    for sec, pnum, sec_text in sections:
        words = sec_text.split()
        if not words:
            continue
        if len(words) <= max_words:
            chunk_text = f"{sec}: {sec_text}" if sec else sec_text
            out.append(Chunk(f"{doc}#{n}", doc, chunk_text, page=pnum, section_heading=sec, **fields))
            n += 1
        else:
            i = 0
            while i < len(words):
                sub = " ".join(words[i : i + max_words]).strip()
                if sub:
                    chunk_text = f"{sec}: {sub}" if sec else sub
                    out.append(Chunk(f"{doc}#{n}", doc, chunk_text, page=pnum, section_heading=sec, **fields))
                    n += 1
                if i + max_words >= len(words):
                    break
                i += step
    return out


STRATEGIES = {
    "fixed": chunk_fixed,
    "paragraph": chunk_paragraph,
    "sentence_window": chunk_sentence_window,
    "heading_aware": chunk_heading_aware,
}
