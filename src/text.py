import re

STOP = set("""a an the is are was were be been of to in on for and or with by at from as that this it its
what which who whom how when where why do does did can could may might must should shall will would i we you they
my our your their me us them if then than so such not no per any each all up out about into over after before""".split())


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def content_tokens(text):
    return [t for t in tokenize(text) if t not in STOP]


def stem(t):
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) > len(suf) + 2:
            return t[: -len(suf)]
    return t


def terms(text):
    """Content tokens, lightly stemmed. Used by every retriever."""
    return [stem(t) for t in content_tokens(text)]


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]
