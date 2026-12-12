"""Provider-agnostic LLM client for FindSRM.

Providers selected by env var LLM_PROVIDER:
- none      : (default) offline mode; raises if called directly
- gemini    : recommended free-tier provider via Google AI Studio (GEMINI_API_KEY)
- anthropic : Anthropic Claude API (ANTHROPIC_API_KEY)
- ollama    : local Ollama HTTP server (OLLAMA_BASE_URL, OLLAMA_MODEL)
- fake      : deterministic test-only provider (never written to results tables)

Safety controls:
- Hard spending cap via LLM_MAX_USD checked against results/llm_usage.jsonl
- Dry-run cost estimator (dry_run=True or LLM_DRY_RUN=1) with confirmation hook
- Retry limit via LLM_MAX_RETRIES with backoff on transient HTTP/network errors
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_MODELS = {
    "anthropic": "claude-haiku-4-5",
    "gemini": "gemini-2.5-flash",
    "ollama": "llama3.2",
    "fake": "fake-llm-test-only",
    "none": "none",
}

# Approximate USD per 1M tokens (input, output). Gemini free tier / local Ollama = $0.00.
PRICING_PER_1M = {
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-sonnet-4-5": (3.00, 15.00),
    "gemini-2.5-flash": (0.00, 0.00),
    "gemini-2.0-flash": (0.00, 0.00),
}


class SpendingCapError(RuntimeError):
    """Raised when a call would exceed LLM_MAX_USD."""


class LLMUnavailableError(RuntimeError):
    """Raised when LLM_PROVIDER=none or required API key is missing."""


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float
    dry_run: bool = False


def estimate_tokens(text):
    """Conservative ~4 chars/token estimate for pre-call budget checks."""
    return max(1, (len(text or "") + 3) // 4)


def compute_cost_usd(model, input_tokens, output_tokens, provider="none"):
    if provider in ("ollama", "fake", "none"):
        return 0.0
    in_rate, out_rate = PRICING_PER_1M.get(model, (1.00, 5.00))
    return (input_tokens * in_rate + output_tokens * out_rate) / 1_000_000.0


def get_cumulative_spend(usage_path="results/llm_usage.jsonl"):
    if not os.path.isfile(usage_path):
        return 0.0
    total = 0.0
    with open(usage_path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                if not rec.get("dry_run"):
                    total += float(rec.get("cost_usd", 0.0))
            except Exception:
                continue
    return total


class FakeLLMProvider:
    """Deterministic test double ONLY for unit tests (never use in results/)."""

    def __init__(self, handler=None):
        self.calls = []
        self.handler = handler

    def __call__(self, system, user, max_tokens, model="fake-llm-test-only"):
        self.calls.append({"system": system, "user": user, "model": model, "max_tokens": max_tokens})
        if callable(self.handler):
            text = self.handler(system, user, model, max_tokens)
        else:
            text = "I don't know."
        return text, estimate_tokens(system + user), estimate_tokens(text)


class LLMClient:
    """Unified LLM wrapper enforcing provider selection, spending cap, dry-run, retries, and logging."""

    def __init__(
        self,
        provider=None,
        model=None,
        max_usd=None,
        max_retries=None,
        dry_run=None,
        usage_path="results/llm_usage.jsonl",
        fake_provider=None,
    ):
        self.provider = (provider or os.getenv("LLM_PROVIDER", "none")).strip().lower()
        self.model = model or os.getenv("LLM_MODEL") or (
            os.getenv("OLLAMA_MODEL", DEFAULT_MODELS["ollama"])
            if self.provider == "ollama"
            else DEFAULT_MODELS.get(self.provider, "none")
        )
        self.max_usd = float(max_usd if max_usd is not None else os.getenv("LLM_MAX_USD", "1.00"))
        self.max_retries = int(max_retries if max_retries is not None else os.getenv("LLM_MAX_RETRIES", "2"))
        self.dry_run = bool(dry_run if dry_run is not None else os.getenv("LLM_DRY_RUN", "0") == "1")
        self.usage_path = usage_path
        self.fake_provider = fake_provider

    def is_enabled(self):
        return self.provider != "none" and os.getenv("RAG_OFFLINE", "") != "1"

    def estimate_call(self, system, user, max_tokens=300):
        in_tok = estimate_tokens(system) + estimate_tokens(user)
        est_cost = compute_cost_usd(self.model, in_tok, max_tokens, provider=self.provider)
        return in_tok, max_tokens, est_cost

    def _log_usage(self, resp, purpose):
        # Never write test fake provider calls to production results/llm_usage.jsonl
        if self.provider == "fake" and os.path.abspath(self.usage_path) == os.path.abspath("results/llm_usage.jsonl"):
            return
        os.makedirs(os.path.dirname(self.usage_path) or ".", exist_ok=True)
        rec = {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "purpose": purpose,
            "provider": resp.provider,
            "model": resp.model,
            "input_tokens": resp.input_tokens,
            "output_tokens": resp.output_tokens,
            "total_tokens": resp.total_tokens,
            "cost_usd": round(resp.cost_usd, 6),
            "dry_run": resp.dry_run,
        }
        with open(self.usage_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

    def _call_anthropic(self, system, user, max_tokens):
        key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        if not key:
            raise LLMUnavailableError("ANTHROPIC_API_KEY is not set.")
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=45) as r:
            data = json.loads(r.read().decode("utf-8"))
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        usage = data.get("usage", {})
        return text, int(usage.get("input_tokens", estimate_tokens(system + user))), int(usage.get("output_tokens", estimate_tokens(text)))

    def _call_gemini(self, system, user, max_tokens):
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key:
            raise LLMUnavailableError("GEMINI_API_KEY is not set.")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={key}"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.0},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=45) as r:
            data = json.loads(r.read().decode("utf-8"))
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
        um = data.get("usageMetadata", {})
        return (
            text,
            int(um.get("promptTokenCount", estimate_tokens(system + user))),
            int(um.get("candidatesTokenCount", estimate_tokens(text))),
        )

    def _call_ollama(self, system, user, max_tokens):
        base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "options": {"temperature": 0.0, "num_predict": max_tokens},
        }
        req = urllib.request.Request(
            f"{base}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
        text = data.get("message", {}).get("content", "")
        return (
            text,
            int(data.get("prompt_eval_count", estimate_tokens(system + user))),
            int(data.get("eval_count", estimate_tokens(text))),
        )

    def generate(self, system, user, max_tokens=300, purpose="generate", confirm_fn=None):
        if self.provider == "none":
            raise LLMUnavailableError("LLM_PROVIDER is 'none' (offline mode). Set LLM_PROVIDER=gemini|anthropic|ollama.")

        est_in, est_out, est_cost = self.estimate_call(system, user, max_tokens=max_tokens)
        spent = get_cumulative_spend(self.usage_path)
        if spent + est_cost > self.max_usd:
            raise SpendingCapError(
                f"Estimated call cost (${est_cost:.4f}) + prior spend (${spent:.4f}) exceeds LLM_MAX_USD (${self.max_usd:.2f})."
            )

        if self.dry_run:
            resp = LLMResponse(
                text=f"[DRY RUN] provider={self.provider} model={self.model} est_tokens={est_in}+{est_out} est_cost=${est_cost:.5f}",
                provider=self.provider,
                model=self.model,
                input_tokens=est_in,
                output_tokens=est_out,
                total_tokens=est_in + est_out,
                cost_usd=est_cost,
                dry_run=True,
            )
            self._log_usage(resp, purpose)
            if confirm_fn is None or not confirm_fn(resp):
                return resp

        dispatch = {
            "anthropic": self._call_anthropic,
            "gemini": self._call_gemini,
            "ollama": self._call_ollama,
            "fake": self.fake_provider,
        }
        fn = dispatch.get(self.provider)
        if fn is None:
            raise LLMUnavailableError(f"Unsupported LLM_PROVIDER={self.provider!r}")

        last_err = None
        for attempt in range(self.max_retries + 1):
            try:
                text, in_tok, out_tok = fn(system, user, max_tokens)
                cost = compute_cost_usd(self.model, in_tok, out_tok, provider=self.provider)
                resp = LLMResponse(
                    text=text.strip(),
                    provider=self.provider,
                    model=self.model,
                    input_tokens=in_tok,
                    output_tokens=out_tok,
                    total_tokens=in_tok + out_tok,
                    cost_usd=cost,
                    dry_run=False,
                )
                self._log_usage(resp, purpose)
                return resp
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = exc
                if attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise
        raise last_err
