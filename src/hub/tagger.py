"""Suggest taxonomy tags for a new document from its title and text.

Keyword rules come from taxonomy.yaml, so improving the tagger means improving
the taxonomy guide, which keeps people and the tool in step. Suggestions are a
starting point for a human tagger, never a final answer."""
from __future__ import annotations

import re

from .taxonomy import FIELDS, Taxonomy

DEFAULTS = {"asset_class": "Multi-asset", "region": "Global", "content_type": "Insight article", "sector": "Cross-sector"}
TITLE_WEIGHT = 3


def _count(text: str, kw: str) -> int:
    return len(re.findall(r"(?<![a-z0-9])" + re.escape(kw) + r"s?(?![a-z0-9])", text))


def suggest(tax: Taxonomy, title: str, body: str = "") -> dict:
    t, b = title.lower(), body.lower()
    out, scores = {}, {}
    for f in FIELDS:
        sc = {}
        for v in tax.values(f):
            kws = tax.keywords(f, v)
            sc[v] = sum(TITLE_WEIGHT * _count(t, k) + _count(b, k) for k in kws)
        scores[f] = sc
        best = max(sc.values()) if sc else 0
        if tax.is_multi(f):
            chosen = [v for v, s in sorted(sc.items(), key=lambda kv: -kv[1]) if s > 0 and s >= 0.5 * best][:3]
            if not chosen and f in DEFAULTS:
                chosen = [DEFAULTS[f]]
            out[f] = chosen
        else:
            out[f] = max(sc, key=lambda v: (sc[v], -tax.values(f).index(v))) if best > 0 else DEFAULTS.get(f, "")
    return {"tags": out, "scores": scores}


def agreement(tax: Taxonomy, records: list[dict]) -> dict:
    """How often the suggestion matches the human tag, per single-value field (title + takeaway only)."""
    res = {f: 0 for f in ("asset_class", "region", "content_type")}
    for r in records:
        s = suggest(tax, r["title"], r.get("takeaway", ""))["tags"]
        for f in res:
            res[f] += int(s[f] == r[f])
    n = max(len(records), 1)
    return {f: v / n for f, v in res.items()} | {"n": len(records)}
