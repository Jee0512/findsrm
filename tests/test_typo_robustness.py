"""Tests for Part 1 Item 3: Corpus-vocabulary spell normalization & character n-gram typo matching."""
from src.ingest import build_chunks
from src.normalize import CorpusNormalizer, char_ngram_similarity
from src.pipeline import RAG


def test_corpus_normalizer_fixes_typos_and_preserves_valid_tokens():
    chunks = build_chunks("data/docs", "paragraph", include_samples=False)
    norm = CorpusNormalizer(chunks)

    fixed_q, edits = norm.normalize_query("What is the minmum attendnce and condonaton for MCA 2020?")
    assert "attendance" in fixed_q.lower()
    assert "condonation" in fixed_q.lower()
    assert "2020" in fixed_q
    assert len(edits) >= 2

    # Clean query without typos must suffer zero destructive distortion
    clean = "What is the minimum attendance required to write the end semester exam?"
    clean_out, clean_edits = norm.normalize_query(clean)
    assert clean_out == clean
    assert clean_edits == []

    # Character n-gram similarity distinguishes close typos vs unrelated tokens
    assert char_ngram_similarity("examinations", "examinaton") > 0.40
    assert char_ngram_similarity("examinations", "cafeteria") < 0.20


def test_rag_typo_retrieval_improves_without_breaking_clean_queries():
    rag = RAG(docs_dir="data/docs", include_samples=False, typo_normalize=True)
    out = rag.ask("minmum attendnce condonaton percentage", batch="2020")
    assert out["abstained"] is False
    assert "75%" in out["answer"] or "10%" in out["answer"]

    # Out-of-scope query must still abstain cleanly
    abs_out = rag.ask("What is the campus cafeteria Friday menu?")
    assert abs_out["abstained"] is True
