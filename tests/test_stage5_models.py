"""Stage 5 pytest suite: MiniLM disk cache, CrossEncoder rerank, and FakeLLMProvider tests.

NOTE: All LLM tests here use FakeLLMProvider in tmp_path and NEVER write to results/ tables.
"""
import importlib.util
import json
import os
import sys
import urllib.error

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.chunking import Chunk
from src.generate import no_rag_answer, strict_llm_answer
from src.judge import compare_scores, judge_answer, pearson_r, run_no_rag_baseline, spearman_rho
from src.llm import FakeLLMProvider, LLMClient, LLMUnavailableError, SpendingCapError, load_env_file
from src.pipeline import RAG
from src.rerank import cross_encoder_rerank
from src.retrieval import MiniLMDense


def _has_neural_deps():
    return importlib.util.find_spec("torch") is not None and importlib.util.find_spec("sentence_transformers") is not None


@pytest.mark.skipif(
    os.getenv("CI_SKIP_NEURAL") == "1" or not _has_neural_deps(),
    reason="Skipped in CI: MiniLM/CrossEncoder tests require torch/sentence-transformers and HuggingFace weight downloads.",
)
def test_minilm_disk_cache_and_cross_encoder(tmp_path):
    chunks = [
        Chunk(id="c1", doc="reg.md", text="Students must maintain at least 75% attendance in all courses."),
        Chunk(id="c2", doc="cal.md", text="Even semester classes commence on 01/12/2025."),
        Chunk(id="c3", doc="exam.md", text="Revaluation can be requested within 7 days of results."),
    ]
    cache_dir = str(tmp_path / "cache")
    m1 = MiniLMDense(chunks, cache_dir=cache_dir)
    assert m1.used_cache is False
    assert os.path.isfile(m1.cache_path)

    m2 = MiniLMDense(chunks, cache_dir=cache_dir)
    assert m2.used_cache is True
    s1 = m1.scores("What is the minimum attendance required?")
    s2 = m2.scores("What is the minimum attendance required?")
    assert s1.argmax() == 0
    assert abs(float(s1[0] - s2[0])) < 1e-6

    ranked = cross_encoder_rerank("What is the minimum attendance required?", [1, 2, 0], chunks)
    assert ranked[0] == 0


def test_fake_llm_strict_citations_norag_and_safety(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_OFFLINE", raising=False)
    usage_log = str(tmp_path / "llm_usage.jsonl")

    # 1. Strict citation + refusal via clearly labelled FakeLLMProvider
    def handler(system, user, model, max_tokens):
        if "no-retrieval" in system.lower() or "general knowledge only" in system.lower():
            return "I don't know."
        if "cafeteria" in user.lower():
            return "I don't know."
        return "Minimum attendance is 75% [1]."

    fake = FakeLLMProvider(handler=handler)
    client = LLMClient(provider="fake", usage_path=usage_log, fake_provider=fake)
    ctx = [Chunk(id="mca#17", doc="mca.md", title="MCA Regs", page=18, text="Minimum 75% attendance required.")]

    res_ok = strict_llm_answer("What is minimum attendance?", ctx, client=client)
    assert "[1]" in res_ok["answer"]
    assert res_ok["abstained"] is False
    assert res_ok["tokens"] > 0

    res_refuse = strict_llm_answer("What is the cafeteria menu?", ctx, client=client)
    assert res_refuse["abstained"] is True

    # 2. No-RAG baseline via FakeLLMProvider
    no_rag = no_rag_answer("What is minimum attendance?", client=client)
    assert no_rag["abstained"] is True

    # 3. Spending cap enforcement
    with open(usage_log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cost_usd": 0.99, "dry_run": False}) + "\n")
    capped_client = LLMClient(provider="anthropic", model="claude-haiku-4-5", max_usd=0.995, usage_path=usage_log)
    try:
        capped_client.generate("sys", "x" * 20000, max_tokens=500)
        assert False, "Expected SpendingCapError"
    except SpendingCapError:
        pass

    # 4. Dry-run mode logs estimate without calling provider
    dry_fake = FakeLLMProvider()
    dry_client = LLMClient(provider="fake", dry_run=True, usage_path=str(tmp_path / "dry.jsonl"), fake_provider=dry_fake)
    dry_resp = dry_client.generate("sys", "hello", max_tokens=50)
    assert dry_resp.dry_run is True
    assert "[DRY RUN]" in dry_resp.text
    assert len(dry_fake.calls) == 0

    # 5. Retry limit on transient URLError
    attempts = {"n": 0}

    def flaky(system, user, model, max_tokens):
        attempts["n"] += 1
        raise urllib.error.URLError("transient failure")

    retry_client = LLMClient(
        provider="fake",
        max_retries=2,
        usage_path=str(tmp_path / "retry.jsonl"),
        fake_provider=FakeLLMProvider(handler=flaky),
    )
    try:
        retry_client.generate("sys", "hello")
        assert False, "Expected URLError after retries"
    except urllib.error.URLError:
        assert attempts["n"] == 3  # initial + 2 retries

    # 6. Offline none provider raises LLMUnavailableError if called directly
    none_client = LLMClient(provider="none")
    try:
        none_client.generate("sys", "hello")
        assert False, "Expected LLMUnavailableError"
    except LLMUnavailableError:
        pass
    assert run_no_rag_baseline([{"question": "q", "answerable": True}], client=none_client)["status"] == "NOT YET RUN"


def test_judge_rubric_and_human_agreement(tmp_path):
    fake_judge = FakeLLMProvider(
        handler=lambda s, u, m, t: '{"faithfulness": 5, "relevance": 4, "rationale": "Grounded in context."}'
    )
    client = LLMClient(provider="fake", usage_path=str(tmp_path / "judge.jsonl"), fake_provider=fake_judge)
    ctx = [Chunk(id="c1", doc="d.md", text="Minimum attendance is 75%.")]
    scored = judge_answer("Min attendance?", "Minimum attendance is 75% [1].", ctx, client=client)
    assert scored["faithfulness"] == 5
    assert scored["relevance"] == 4

    human_csv = tmp_path / "human.csv"
    human_csv.write_text(
        "id,category,doc,question,human_faithfulness_1_to_5,human_relevance_1_to_5,notes\n"
        "1,numeric,d.md,Q1,5,5,\n"
        "2,numeric,d.md,Q2,3,4,\n"
        "3,numeric,d.md,Q3,1,2,\n",
        encoding="utf-8",
    )
    judge_rows = [
        {"question": "Q1", "judge_faithfulness": 5, "judge_relevance": 5, "overlap_faithfulness": 0.95},
        {"question": "Q2", "judge_faithfulness": 3, "judge_relevance": 3, "overlap_faithfulness": 0.65},
        {"question": "Q3", "judge_faithfulness": 1, "judge_relevance": 2, "overlap_faithfulness": 0.20},
    ]
    agr = compare_scores(judge_rows, human_csv=str(human_csv))
    assert agr["judge_vs_overlap_pearson_r"] > 0.9
    assert agr["judge_vs_human_faith_pearson_r"] == 1.0
    assert agr["judge_vs_human_faith_within_1"] == 1.0
    assert abs(pearson_r([1, 2, 3], [1, 2, 3]) - 1.0) < 1e-6
    assert abs(spearman_rho([1, 2, 3], [1, 2, 3]) - 1.0) < 1e-6


def test_offline_default_rag_still_zero_cost():
    rag = RAG(docs_dir="data/docs")
    out = rag.ask("What is the minimum attendance required to write the end semester examination?")
    assert out["abstained"] is False
    assert out["tokens"] == 0
    assert out["cost_usd"] == 0.0


def test_env_loading_404_masking_caching_and_pacing(tmp_path, monkeypatch):
    import io

    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("RAG_OFFLINE", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_PROVIDER=gemini\n"
        "LLM_MODEL=gemini-custom-test\n"
        "GEMINI_API_KEY=SECRET_TEST_KEY_123\n"
        "RAG_OFFLINE=0\n",
        encoding="utf-8",
    )
    loaded = load_env_file(str(env_file))
    assert loaded["LLM_MODEL"] == "gemini-custom-test"

    client_env = LLMClient(env_path=str(env_file), usage_path=str(tmp_path / "u1.jsonl"))
    assert client_env.provider == "gemini"
    assert client_env.model == "gemini-custom-test"
    assert client_env.is_enabled() is True

    # 404 from Gemini produces clear model-not-found error with API key masked
    def fake_urlopen_404(req, timeout=45):
        raise urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com/v1beta/models/bad-model:generateContent?key=SECRET_TEST_KEY_123",
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=io.BytesIO(b'{"error":{"code":404,"message":"Model not found"}}'),
        )

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen_404)
    c404 = LLMClient(
        provider="gemini",
        model="bad-model",
        max_retries=0,
        usage_path=str(tmp_path / "u404.jsonl"),
    )
    with pytest.raises(LLMUnavailableError) as exc_info:
        c404.generate("sys", "hello", max_tokens=16)
    msg = str(exc_info.value)
    assert "bad-model" in msg
    assert "not found" in msg.lower()
    assert "SECRET_TEST_KEY_123" not in msg

    # Disk response cache prevents duplicate provider calls on identical inputs
    calls = {"n": 0}

    def cached_handler(system, user, model, max_tokens):
        calls["n"] += 1
        return "OK"

    cache_dir = str(tmp_path / "llm_cache")
    c_cached = LLMClient(
        provider="fake",
        model="fake-v1",
        cache_dir=cache_dir,
        min_interval_s=0.0,
        usage_path=str(tmp_path / "ucache.jsonl"),
        fake_provider=FakeLLMProvider(handler=cached_handler),
    )
    r1 = c_cached.generate("sys", "reply with OK", max_tokens=16)
    r2 = c_cached.generate("sys", "reply with OK", max_tokens=16)
    assert r1.text == "OK" and r2.text == "OK"
    assert calls["n"] == 1
    assert r2.cached is True

