"""Answer generation for FindSRM: offline extractive answerer and optional LLM."""
import os
import re

from .rerank import rerank_score
from .text import sentences, terms

TOC_NOISE_RE = re.compile(r"\bno\s+content\s+page\s+no\b|\bpage\s+no\s+nomenclature\b", re.IGNORECASE)
REG_CODE_RE = re.compile(r"\bR\.?\s*\d+\.\d+(?:\.\d+)?\b")


def is_toc_or_noise(sentence):
    """Detect Table-of-Contents lines or blank-page boilerplate from extracted PDFs."""
    s = sentence.strip()
    if not s:
        return True
    if TOC_NOISE_RE.search(s):
        return True
    if "intentionally left blank" in s.lower():
        return True
    # Multiple regulation numbers packed into a single line almost always indicates a TOC entry
    if len(REG_CODE_RE.findall(s)) >= 3:
        return True
    return False


def strip_chunk_prefix(chunk, chunking="paragraph"):
    """Remove the prepended section/document title prefix from chunk text."""
    text = chunk.text
    if chunking != "fixed":
        prefix = f"{chunk.section_heading}: " if getattr(chunk, "section_heading", "") else ""
        if prefix and text.startswith(prefix):
            return text[len(prefix):].strip()
        if ": " in text:
            head, rest = text.split(": ", 1)
            # Only strip when head looks like a short title, not a regulation clause
            if len(head) <= 80 and not head.endswith("."):
                return rest.strip()
    return text.strip()


def extractive_answer(query, ctx, chunking="paragraph", max_sentences=3):
    """Select clean, high-relevance sentences from retrieved chunks using greedy query coverage."""
    cands = []
    seen = set()
    for c in ctx:
        body = strip_chunk_prefix(c, chunking=chunking)
        for s in sentences(body):
            s_clean = re.sub(r"\s+", " ", s).strip()
            if not s_clean or s_clean in seen or is_toc_or_noise(s_clean):
                continue
            seen.add(s_clean)
            cands.append((rerank_score(query, s_clean), s_clean))

    # Fallback if every retrieved sentence looked TOC-like
    if not cands:
        for c in ctx:
            body = strip_chunk_prefix(c, chunking=chunking)
            for s in sentences(body):
                s_clean = re.sub(r"\s+", " ", s).strip()
                if s_clean and s_clean not in seen:
                    seen.add(s_clean)
                    cands.append((rerank_score(query, s_clean), s_clean))

    if not cands:
        return ""

    cands.sort(key=lambda x: -x[0])
    q_terms = set(terms(query))
    picked = []
    uncovered = set(q_terms)
    remaining = list(cands)

    for _ in range(max_sentences):
        if not remaining:
            break
        if not picked:
            best_idx = 0
        else:
            best_idx = max(
                range(len(remaining)),
                key=lambda idx: (
                    len(uncovered & set(terms(remaining[idx][1]))),
                    remaining[idx][0],
                ),
            )
            gain = len(uncovered & set(terms(remaining[best_idx][1])))
            if len(picked) >= 2 and gain == 0:
                break
        _, sent = remaining.pop(best_idx)
        picked.append(sent)
        uncovered -= set(terms(sent))
        if len(picked) >= 2 and not uncovered:
            break

    return " ".join(picked)


def llm_answer(query, ctx):
    """Optional LLM synthesis (runs only when ANTHROPIC_API_KEY is set and RAG_OFFLINE is unset)."""
    import anthropic

    context = "\n\n".join(
        f"[{i + 1}] ({c.title or c.doc}, p.{getattr(c, 'page', 1)}) {c.text}"
        for i, c in enumerate(ctx)
    )
    msg = anthropic.Anthropic().messages.create(
        model=os.getenv("RAG_MODEL", "claude-haiku-4-5"),
        max_tokens=300,
        system=(
            "Answer ONLY from the provided SRMIST public document context. "
            "Cite sources inline like [1]. If the answer is not in the context, "
            "say exactly: I don't know."
        ),
        messages=[{"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"}],
    )
    return msg.content[0].text
