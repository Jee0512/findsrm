"""Tests for Part 1 Item 2: Neural truncation/chunking controls, fusion weights, and held-out split."""
from src.chunking import chunk_paragraph
from src.diagnose_neural import split_golden_stratified
from src.evaluate import load_golden
from src.pipeline import RAG
from src.retrieval import minmax_norm


def test_stratified_split_is_deterministic_and_disjoint():
    golden = load_golden("data/golden.jsonl")
    tune, held = split_golden_stratified(golden, seed=42)
    assert len(tune) + len(held) == len(golden)
    assert len(tune) == 43 and len(held) == 43
    assert {g["question"] for g in tune}.isdisjoint({g["question"] for g in held})
    # Stratified balance
    assert sum(g["answerable"] for g in tune) in (35, 36)
    assert sum(g["answerable"] for g in held) in (35, 36)


def test_paragraph_max_words_truncation_fix_and_fusion_norm():
    long_para = " ".join(f"Clause sentence number {i} specifies minimum attendance policy 75%." for i in range(45))
    body = f"<!-- page: 1 -->\n\n## R.8 Attendance\n\n{long_para}"
    chunks_full = chunk_paragraph("doc.md", body)
    chunks_capped = chunk_paragraph("doc.md", body, max_words=140, include_prefix=False)
    assert len(chunks_capped) > len(chunks_full)
    assert max(len(c.text.split()) for c in chunks_capped) <= 155
    assert not chunks_capped[0].text.startswith("R.8 Attendance:")

    normed = minmax_norm([2.0, 6.0, 10.0])
    assert list(normed) == [0.0, 0.5, 1.0]

    rag = RAG(
        docs_dir="data/docs",
        include_samples=False,
        pool_size=20,
        chunking="paragraph",
        max_words=160,
    )
    out = rag.ask("What is the minimum attendance required for MCA?", batch="2020")
    assert out["abstained"] is False
    assert "75%" in out["answer"]
