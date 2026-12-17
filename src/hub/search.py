"""Retrieval and answering with citations, and the 'I don't know' rule.

BM25 over brief chunks (and over PDF pages when you ingest your own copies).
web/search.js implements the same tokenizer, scoring and abstention rule, and
tests/test_web_js.py checks the two rank identically.
"""
from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("""a an and are as at be been but by can could did do does for from had has have how i if in into is it its
its me much many my of on or our over per s so than that the their them then there these they this to up us was we what
when where which who why will with would you your about after all also any between both each more most other since such
under very via vs was were tell show give get does did""".split())
SYN = {"pe": ["private", "equity"], "vc": ["venture"], "infra": ["infrastructure"], "fund-raising": ["fundraising"],
       "lps": ["lp"], "gps": ["gp"], "datacenter": ["data", "centre"],
       "center": ["centre"], "centers": ["centre"], "secondaries": ["secondary"]}
K1, B = 1.5, 0.75
MIN_COVERAGE = 0.5


IRREGULAR = {"fell": "fall", "fallen": "fall", "rose": "rise", "risen": "rise", "grew": "grow", "grown": "grow",
             "raised": "raise", "centre": "centre", "center": "centre"}
KIND_WEIGHT = {"data": 1.0, "takeaway": 1.0, "so_what": 0.8, "pdf": 1.0}


def stem(t: str) -> str:
    if t in IRREGULAR:
        return IRREGULAR[t]
    if len(t) > 4 and t.endswith("ies"):
        return t[:-3] + "y"
    if len(t) > 4 and t.endswith("s") and not t.endswith("ss"):
        return t[:-1]
    return t


def tokens(text: str) -> list[str]:
    text = text.lower().replace("fund-raising", "fundraising").replace("’", "'")
    raw = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text)
    return [stem(t) for t in raw if t not in STOP]


def query_tokens(q: str) -> tuple[list[str], list[str]]:
    """Content tokens after synonyms, and the 'specific' ones (proper nouns, numbers) for the abstain rule."""
    out, specific = [], []
    for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9.\-']*", q):
        wl = w.lower().strip(".'").replace("'s", "")
        if wl in STOP or not wl:
            continue
        exp = SYN.get(wl)
        toks = [stem(t) for t in exp] if exp else tokens(wl)
        out += toks
        if (w[0].isupper() and w.lower() not in STOP and not q.startswith(w)) or re.match(r"^\d", w):
            specific += tokens(wl)
    return out, specific


class Index:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.docs = [tokens(c["text"] + " " + c["title"] + " " + c["publisher"]) for c in chunks]
        self.N = len(self.docs)
        self.avgdl = sum(len(d) for d in self.docs) / max(self.N, 1)
        self.df = Counter(t for d in self.docs for t in set(d))
        self.tf = [Counter(d) for d in self.docs]
        self.vocab = set(self.df)

    def idf(self, t: str) -> float:
        n = self.df.get(t, 0)
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    def score(self, qtoks: list[str]) -> list[float]:
        out = []
        for d, tf in zip(self.docs, self.tf):
            s, dl = 0.0, len(d)
            for t in set(qtoks):
                f = tf.get(t, 0)
                if f:
                    s += self.idf(t) * f * (K1 + 1) / (f + K1 * (1 - B + B * dl / self.avgdl))
            out.append(s * KIND_WEIGHT.get(self.chunks[len(out)]["kind"], 1.0))
        return out

    def search(self, q: str, k: int = 5) -> list[dict]:
        qt, _ = query_tokens(q)
        sc = self.score(qt)
        order = sorted(range(self.N), key=lambda i: (-sc[i], self.chunks[i]["id"]))
        return [{**self.chunks[i], "score": round(sc[i], 6)} for i in order[:k] if sc[i] > 0]

    def answer(self, q: str, k: int = 5) -> dict:
        qt, specific = query_tokens(q)
        content = list(dict.fromkeys(qt))
        missing_specific = sorted({t for t in specific if t not in self.vocab})
        oov = [t for t in content if t not in self.vocab]
        hits = self.search(q, k)
        reason = None
        if not content:
            reason = "The question has no searchable words."
        elif missing_specific:
            reason = "The library has nothing on: " + ", ".join(missing_specific) + "."
        elif len(oov) * 2 > len(content):
            reason = "Most of the question's terms are not in the library: " + ", ".join(oov) + "."
        elif not hits:
            reason = "No passage matches the question."
        else:
            top_toks = set(self.docs[[c["id"] for c in self.chunks].index(hits[0]["id"])])
            cov = sum(1 for t in content if t in top_toks) / len(content)
            if cov < MIN_COVERAGE:
                reason = f"The best passage covers only {cov:.0%} of the question's terms."
        if reason:
            return {"question": q, "answered": False, "answer": "I don't know. " + reason, "citations": [], "hits": hits}
        top = hits[0]
        related = [h for h in hits[1:] if h["doc"] != top["doc"] and h["score"] >= 0.6 * top["score"]][:2]
        cite = lambda h: {"doc": h["doc"], "publisher": h["publisher"], "title": h["title"], "where": h["where"],  # noqa: E731
                          "url": h["url"], "chunk": h["id"]}
        return {"question": q, "answered": True, "answer": top["text"], "citations": [cite(top)],
                "related": [{**cite(h), "text": h["text"]} for h in related], "hits": hits}
