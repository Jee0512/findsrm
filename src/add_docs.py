"""Ingest PDFs, HTML pages, and text files from a folder (e.g. data/raw_docs),
clean them, attach front-matter metadata from data/docs_manifest.csv, and print
an ingestion report.

Usage:
    python -m src.add_docs data/raw_docs
    python -m src.add_docs data/raw_docs --ocr --strategy paragraph
"""
import argparse
from collections import Counter
import csv
import glob
import json
import os
import re
from datetime import datetime, timezone

from bs4 import BeautifulSoup
from pypdf import PdfReader

from .chunking import STRATEGIES
from .ingest import build_chunks, load_docs_with_meta, parse_front_matter
from .pipeline import DEFAULT, RAG
from .text import content_tokens

REQUIRED_META = ("title", "url", "topic", "updated")
# Config: only ingest real document extensions from raw_docs (ignores README.md, images, etc.)
INGEST_EXTENSIONS = (".pdf", ".html", ".htm", ".txt")
DOUBLE_EXT_RE = re.compile(r"(?:\.(?:pdf|html|htm|txt|md))+$", re.IGNORECASE)

PAGE_NUM_LINE_RE = re.compile(
    r"^(?:page\s+\d+(?:\s+of\s+\d+)?|-\s*\d+\s*-|\[\s*\d+\s*\]|\d+\s*/\s*\d+|\d{1,4})$",
    re.IGNORECASE,
)


def clean_stem(filename):
    """Strip single or repeated document extensions (e.g. foo.pdf.pdf -> foo)."""
    base = os.path.basename(filename)
    stem = DOUBLE_EXT_RE.sub("", base)
    return stem or os.path.splitext(base)[0]


def clean_text(raw):
    """Normalize line endings, de-hyphenate wrapped words, and preserve clean paragraphs."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    paragraphs = []
    buf = []
    for ln in lines:
        if not ln:
            if buf:
                paragraphs.append(" ".join(buf))
                buf = []
        elif ln.startswith("#") or ln.startswith("<!-- page:"):
            if buf:
                paragraphs.append(" ".join(buf))
                buf = []
            paragraphs.append(ln)
        else:
            buf.append(ln)
    if buf:
        paragraphs.append(" ".join(buf))
    return "\n\n".join(p for p in paragraphs if p)


def _strip_headers_footers_and_page_nums(pages_text):
    """Remove repeated header/footer lines across multi-page PDFs and bare page numbers."""
    page_lines = [
        [re.sub(r"[ \t]+", " ", ln).strip() for ln in p.splitlines() if ln.strip()]
        for p in pages_text
    ]
    repeated = set()
    if len(page_lines) >= 3:
        top_counts = Counter()
        bot_counts = Counter()
        for lines in page_lines:
            for ln in lines[:2]:
                top_counts[ln] += 1
            for ln in lines[-2:]:
                bot_counts[ln] += 1
        threshold = max(2, len(page_lines) // 2 + 1)
        repeated = {ln for ln, c in top_counts.items() if c >= threshold} | {
            ln for ln, c in bot_counts.items() if c >= threshold
        }

    cleaned_pages = []
    for lines in page_lines:
        kept = [ln for ln in lines if ln not in repeated and not PAGE_NUM_LINE_RE.match(ln)]
        cleaned_pages.append("\n".join(kept))
    return cleaned_pages


def _ocr_pdf(path):
    """Optional OCR fallback for scanned PDFs when pytesseract + pdf2image are installed."""
    try:
        from pdf2image import convert_from_path
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(
            "OCR requested (--ocr), but optional packages 'pdf2image' and 'pytesseract' "
            "(plus Tesseract binary) are not installed."
        ) from exc

    images = convert_from_path(path)
    return [pytesseract.image_to_string(img) for img in images]


def _extract_pdf(path, use_ocr=False):
    """Extract PDF pages, clean headers/footers/page numbers, and detect scanned PDFs."""
    reader = PdfReader(path)
    num_pages = len(reader.pages)
    raw_pages = [page.extract_text() or "" for page in reader.pages]
    non_empty_chars = sum(len(p.strip()) for p in raw_pages)

    scanned = num_pages > 0 and non_empty_chars < 20
    if scanned:
        if use_ocr:
            raw_pages = _ocr_pdf(path)
            non_empty_chars = sum(len(p.strip()) for p in raw_pages)
            scanned = non_empty_chars < 20
        else:
            return {"title": "", "pages": num_pages, "scanned": True}, ""

    cleaned_pages = _strip_headers_footers_and_page_nums(raw_pages)
    annotated = []
    for idx, ptext in enumerate(cleaned_pages, 1):
        if ptext.strip():
            annotated.append(f"<!-- page: {idx} -->\n\n{ptext}")

    pdf_title = ""
    if reader.metadata and getattr(reader.metadata, "title", None):
        pdf_title = str(reader.metadata.title).strip()

    return {"title": pdf_title, "pages": num_pages, "scanned": False}, clean_text("\n\n".join(annotated))


def _extract_html(path):
    """Extract clean text and headings from HTML using BeautifulSoup."""
    with open(path, encoding="utf-8", errors="replace") as f:
        raw = f.read()

    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "aside"]):
        tag.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    root = soup.body or soup
    blocks = []
    for el in root.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
        txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
        if not txt:
            continue
        if el.name in ("h1", "h2", "h3", "h4"):
            level = int(el.name[1])
            blocks.append(f"{'#' * level} {txt}")
        else:
            blocks.append(txt)

    if not blocks:
        blocks = [re.sub(r"\s+", " ", root.get_text(" ", strip=True)).strip()]

    return {"title": title, "pages": 1, "scanned": False}, clean_text("\n\n".join(b for b in blocks if b))


def _extract_text_or_md(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        raw = f.read()
    meta, body = parse_front_matter(raw)
    page_count = max(1, len(re.findall(r"<!--\s*page:\s*\d+\s*-->", body)))
    return {**meta, "pages": page_count, "scanned": False}, clean_text(body)


def _load_manifest_rows(manifest_csv="data/docs_manifest.csv"):
    """Load rows from docs_manifest.csv and build lookups by file, clean_stem, and title."""
    rows = []
    by_file = {}
    by_stem = {}
    by_title = {}
    if not os.path.isfile(manifest_csv):
        return rows, by_file, by_stem, by_title
    with open(manifest_csv, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append(row)
            fval = (row.get("file") or "").strip().lower()
            if fval:
                by_file[fval] = row
                by_stem[clean_stem(fval)] = row
            tval = (row.get("title") or "").strip().lower()
            if tval:
                by_title[tval] = row
    return rows, by_file, by_stem, by_title


def _format_front_matter(meta):
    lines = ["---"]
    for key in REQUIRED_META:
        val = str(meta.get(key, "")).replace("\n", " ").strip()
        lines.append(f"{key}: {val}")
    lines.append("---")
    return "\n".join(lines)


def _infer_title(filename, meta, body):
    if meta.get("title"):
        return meta["title"]
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("#"):
            return s.lstrip("# ").strip()
    return clean_stem(filename).replace("_", " ").replace("-", " ").title()


def add_and_reindex(
    source_folder,
    docs_dir="data/docs",
    strategy=DEFAULT["chunking"],
    manifest_path="data/index_meta.json",
    manifest_csv="data/docs_manifest.csv",
    use_ocr=False,
    include_samples=False,
    default_topic="",
    default_url="",
    default_updated="",
):
    if not os.path.isdir(source_folder):
        raise FileNotFoundError(f"Source folder does not exist: {source_folder}")

    os.makedirs(docs_dir, exist_ok=True)
    same_dir = os.path.abspath(source_folder) == os.path.abspath(docs_dir)
    allowed_exts = INGEST_EXTENSIONS if not same_dir else INGEST_EXTENSIONS + (".md",)

    all_files = sorted(p for p in glob.glob(os.path.join(source_folder, "*")) if os.path.isfile(p))
    src_files = []
    ignored_files = []
    for p in all_files:
        ext = os.path.splitext(p)[1].lower()
        if ext in allowed_exts:
            src_files.append(p)
        else:
            ignored_files.append(os.path.basename(p))

    manifest_rows, by_file, by_stem, by_title = _load_manifest_rows(manifest_csv)
    today = default_updated or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    ingested = []
    scanned_pdfs = []
    warnings = []
    seen_stems = set()
    total_pages = 0

    for path in src_files:
        ext = os.path.splitext(path)[1].lower()
        base_name = os.path.basename(path)
        stem = clean_stem(base_name)
        seen_stems.add(stem.lower())

        if ext == ".pdf":
            extracted, body = _extract_pdf(path, use_ocr=use_ocr)
            out_name = f"{stem}.md"
        elif ext in (".html", ".htm"):
            extracted, body = _extract_html(path)
            out_name = f"{stem}.md"
        else:
            extracted, body = _extract_text_or_md(path)
            out_name = f"{stem}.md" if ext == ".txt" else base_name

        total_pages += extracted.get("pages", 1)
        if extracted.get("scanned"):
            scanned_pdfs.append({"file": base_name, "pages": extracted.get("pages", 0)})
            continue

        if same_dir and ext == ".md" and all(extracted.get(k) for k in REQUIRED_META):
            continue

        title = _infer_title(base_name, extracted, body)
        csv_row = (
            by_file.get(base_name.lower())
            or by_stem.get(stem.lower())
            or by_title.get(title.lower())
            or {}
        )
        if not csv_row and manifest_rows:
            warnings.append(f"File has no matching row in {manifest_csv}: {base_name}")

        merged_meta = {
            "title": csv_row.get("title") or title,
            "url": extracted.get("url") or csv_row.get("url") or default_url,
            "topic": extracted.get("topic") or csv_row.get("topic") or default_topic or "General",
            "updated": extracted.get("updated") or csv_row.get("date_downloaded") or today,
        }

        dest = os.path.join(docs_dir, out_name)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(f"{_format_front_matter(merged_meta)}\n{body}\n")
        ingested.append({"source": base_name, "output": out_name, "pages": extracted.get("pages", 1), **merged_meta})

    # Warn on official manifest rows that have no matching file in source_folder
    for row in manifest_rows:
        src_type = (row.get("source_type") or "official").strip().lower()
        if src_type == "sample":
            continue
        m_file = (row.get("file") or "").strip()
        if not m_file:
            continue
        m_stem = clean_stem(m_file).lower()
        if m_stem not in seen_stems:
            warnings.append(f"Manifest row missing file in {source_folder}: {m_file} ({row.get('title', '')})")

    docs_meta = load_docs_with_meta(docs_dir)
    doc_records = []
    for doc_name, (meta, _) in docs_meta.items():
        missing = [k for k in REQUIRED_META if not meta.get(k)]
        if missing:
            warnings.append(f"{doc_name}: missing front-matter fields {', '.join(missing)}")
        doc_records.append(
            {
                "doc": doc_name,
                "title": meta.get("title", doc_name),
                "url": meta.get("url", ""),
                "topic": meta.get("topic", ""),
                "updated": meta.get("updated", ""),
            }
        )

    chunks = build_chunks(docs_dir, strategy=strategy, include_samples=include_samples)
    empty_chunks = [c.id for c in chunks if not c.text.strip()]
    suspicious_chunks = [
        {"id": c.id, "len": len(c.text.strip()), "preview": c.text[:60]}
        for c in chunks
        if 0 < len(c.text.strip()) < 25 or not content_tokens(c.text)
    ]

    rag = RAG(docs_dir=docs_dir, include_samples=include_samples, chunking=strategy)
    report = {
        "indexed_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "docs_dir": docs_dir,
        "strategy": strategy,
        "allowed_extensions": list(INGEST_EXTENSIONS),
        "source_files_seen": len(src_files),
        "ignored_files": ignored_files,
        "documents_indexed": len(doc_records),
        "total_pages": total_pages,
        "total_chunks": len(chunks),
        "empty_chunks": empty_chunks,
        "suspicious_chunks": suspicious_chunks,
        "scanned_pdfs": scanned_pdfs,
        "topics": rag.topics(),
        "docs": doc_records,
    }
    os.makedirs(os.path.dirname(manifest_path) or ".", exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report, ingested, warnings


def print_ingestion_report(report, ingested, warnings):
    print("=== FindSRM Ingestion Report ===")
    print(f"Strategy          : {report['strategy']}")
    print(f"Allowed exts      : {', '.join(report['allowed_extensions'])}")
    print(f"Source files seen : {report['source_files_seen']}")
    if report["ignored_files"]:
        print(f"Ignored non-docs  : {', '.join(report['ignored_files'])}")
    print(f"Documents indexed : {report['documents_indexed']}")
    print(f"Total pages       : {report['total_pages']}")
    print(f"Total chunks      : {report['total_chunks']}")
    print(f"Empty chunks      : {len(report['empty_chunks'])}")
    print(f"Suspicious chunks : {len(report['suspicious_chunks'])}")
    print(f"Scanned PDFs      : {len(report['scanned_pdfs'])}")
    print(f"Topics            : {', '.join(report['topics'])}")

    if ingested:
        print("\nIngested/updated documents:")
        for item in ingested:
            print(f"  - {item['source']} -> {item['output']} (pages={item['pages']}, topic={item['topic']})")
    if report["scanned_pdfs"]:
        print("\nWARNING - Scanned PDFs with no extractable text (re-run with --ocr after installing pytesseract + pdf2image):")
        for sp in report["scanned_pdfs"]:
            print(f"  - {sp['file']} ({sp['pages']} page(s))")
    if report["suspicious_chunks"]:
        print("\nSuspiciously short chunks (<25 chars):")
        for sc in report["suspicious_chunks"]:
            print(f"  - {sc['id']} ({sc['len']} chars): {sc['preview']!r}")
    for w in warnings:
        print(f"WARNING: {w}")


def main():
    ap = argparse.ArgumentParser(description="Ingest PDFs, HTML, and text files from a folder and re-index FindSRM.")
    ap.add_argument("folder", help="Folder containing .pdf, .html, .htm, or .txt files")
    ap.add_argument("--docs-dir", default="data/docs", help="Target docs directory (default: data/docs)")
    ap.add_argument("--strategy", default=DEFAULT["chunking"], choices=list(STRATEGIES))
    ap.add_argument("--manifest", default="data/index_meta.json", help="Output index manifest path")
    ap.add_argument("--manifest-csv", default="data/docs_manifest.csv", help="Manifest CSV with metadata")
    ap.add_argument("--ocr", action="store_true", help="Attempt OCR on scanned PDFs (requires pytesseract + pdf2image)")
    ap.add_argument("--include-samples", action="store_true", help="Include data/sample_docs/ in index stats (dev only)")
    ap.add_argument("--topic", default="", help="Default topic if not in front-matter/manifest")
    ap.add_argument("--url", default="", help="Default source URL if not in front-matter/manifest")
    ap.add_argument("--updated", default="", help="Default updated date (YYYY-MM-DD)")
    args = ap.parse_args()

    report, ingested, warnings = add_and_reindex(
        args.folder,
        docs_dir=args.docs_dir,
        strategy=args.strategy,
        manifest_path=args.manifest,
        manifest_csv=args.manifest_csv,
        use_ocr=args.ocr,
        include_samples=args.include_samples,
        default_topic=args.topic,
        default_url=args.url,
        default_updated=args.updated,
    )
    print_ingestion_report(report, ingested, warnings)


if __name__ == "__main__":
    main()
