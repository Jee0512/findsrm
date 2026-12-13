"""Corpus-vocabulary spell normalizer and character n-gram similarity for typo robustness."""
from collections import Counter
import re

from .text import STOP, stem

ALPHA_TOKEN_RE = re.compile(r"[A-Za-z]+")


def damerau_levenshtein(a, b):
    """Optimal string alignment distance supporting insertions, deletions, subs, and transpositions."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, d[i - 2][j - 2] + 1)
            d[i][j] = best
    return d[la][lb]


def char_ngrams(token, n=3):
    """Return boundary-padded character n-gram set for fuzzy token comparison."""
    t = f"^{token.lower()}$"
    if len(t) <= n:
        return {t}
    return {t[i : i + n] for i in range(len(t) - n + 1)}


def char_ngram_similarity(a, b, n=3):
    """Jaccard similarity over boundary-padded character n-grams."""
    ga, gb = char_ngrams(a, n=n), char_ngrams(b, n=n)
    union = ga | gb
    return len(ga & gb) / len(union) if union else 0.0


class CorpusNormalizer:
    """Spell corrector backed strictly by words observed in indexed chunks + standard stopwords."""

    def __init__(self, chunks):
        self.vocab = Counter()
        for c in chunks or []:
            text = f"{c.title} {c.section_heading} {c.text}"
            for tok in ALPHA_TOKEN_RE.findall(text.lower()):
                if len(tok) >= 2:
                    self.vocab[tok] += 1
        self.known = {w for w, cnt in self.vocab.items() if cnt >= 2} | STOP
        self.known_raw = set(self.vocab.keys()) | STOP
        self.known_stems = {stem(w) for w in self.known_raw}
        self.by_len = {}
        for word in self.known:
            self.by_len.setdefault(len(word), []).append(word)
        self.ngrams_cache = {w: char_ngrams(w, n=3) for w in self.known if len(w) >= 3}

    def _correct_token(self, tok):
        low = tok.lower()
        if len(low) < 3 or low in self.known_raw or stem(low) in self.known_stems:
            return tok

        max_ed = 1 if len(low) <= 5 else 2
        q_ng = char_ngrams(low, n=3)
        best = None
        for cand_len in range(max(3, len(low) - max_ed), len(low) + max_ed + 1):
            for cand in self.by_len.get(cand_len, ()):
                # Preserve distinct starting letters unless only leading character was dropped (e.g. rite -> write)
                if cand[0] != low[0] and not cand.endswith(low):
                    continue
                # Avoid shrinking an unknown English word to a tiny rare fragment
                if self.vocab.get(cand, 0) < 3 and cand not in STOP:
                    continue
                c_ng = self.ngrams_cache.get(cand)
                if not c_ng:
                    continue
                inter = len(q_ng & c_ng)
                ng_sim = inter / len(q_ng | c_ng)
                if ng_sim < 0.35:
                    continue
                ed = damerau_levenshtein(low, cand)
                if ed > max_ed:
                    continue
                if len(low) == 3 and self.vocab.get(cand, 0) < 5 and cand not in STOP:
                    continue
                if len(low) >= 6 and ng_sim < 0.42:
                    continue
                score = (-ed, ng_sim, self.vocab.get(cand, 0) + (100 if cand in STOP else 0))
                if best is None or score > best[0]:
                    best = (score, cand)
        return best[1] if best is not None else tok

    def normalize_query(self, query):
        """Replace unknown typo tokens with nearest corpus-vocabulary matches; return (normalized, edits)."""
        if not query or not self.vocab:
            return query, []
        edits = []

        def _repl(m):
            orig = m.group(0)
            corr = self._correct_token(orig)
            if corr.lower() != orig.lower():
                edits.append({"from": orig, "to": corr})
                return corr
            return orig

        normalized = ALPHA_TOKEN_RE.sub(_repl, query)
        return normalized, edits
