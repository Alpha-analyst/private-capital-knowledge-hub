"""The library index: load, validate, render briefs, build chunks and coverage views."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

from .taxonomy import ROOT, Taxonomy, stem_is_valid

MULTI = ("lifecycle", "sector", "themes")


@dataclass
class Library:
    index: pd.DataFrame
    briefs: dict
    tax: Taxonomy
    problems: list[str] = field(default_factory=list)

    def record(self, rid: str) -> dict:
        r = self.index[self.index.id == rid]
        if r.empty:
            raise KeyError(rid)
        return r.iloc[0].to_dict()


def _split(v) -> list[str]:
    if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
        return []
    return [s.strip() for s in str(v).split(";") if s.strip()]


def load(tax: Taxonomy, root: Path = ROOT) -> Library:
    idx = pd.read_csv(root / "index" / "library_index.csv", dtype=str).fillna("")
    with open(root / "briefs" / "briefs.yaml") as fh:
        briefs = yaml.safe_load(fh)
    lib = Library(index=idx, briefs=briefs, tax=tax)
    lib.problems = validate(lib)
    idx["file_stem"] = [
        tax.file_stem(r.published, r.pub_code, r.asset_class, r.region, briefs.get(r.id, {}).get("slug") or r.title)
        for r in idx.itertuples()
    ]
    return lib


def validate(lib: Library) -> list[str]:
    errs = []
    idx = lib.index
    if idx.id.duplicated().any():
        errs.append(f"Duplicate ids: {idx[idx.id.duplicated()].id.tolist()}")
    if idx.url.duplicated().any():
        errs.append("Duplicate URLs")
    for r in idx.to_dict(orient="records"):
        tags = {f: _split(r[f]) if f in MULTI else [r[f]] if r[f] else [] for f in
                ("asset_class", "lifecycle", "region", "sector", "content_type", "themes")}
        for e in lib.tax.validate(tags):
            errs.append(f"{r['id']}: {e}")
        if r["status"] not in ("brief", "queue"):
            errs.append(f"{r['id']}: status must be brief or queue")
        if r["status"] == "brief" and r["id"] not in lib.briefs:
            errs.append(f"{r['id']}: marked brief but has no entry in briefs.yaml")
        if r["status"] == "brief" and not r["takeaway"]:
            errs.append(f"{r['id']}: brief needs a one-line takeaway")
        if r["status"] == "queue" and r["takeaway"]:
            errs.append(f"{r['id']}: queued report should not carry a takeaway nobody has checked")
        if not r["url"].startswith("https://"):
            errs.append(f"{r['id']}: URL must be https")
        if len(r["published"]) != 10:
            errs.append(f"{r['id']}: published must be YYYY-MM-DD")
    for bid in lib.briefs:
        if bid not in set(idx.id):
            errs.append(f"briefs.yaml has {bid}, which is not in the index")
    return errs


def tags_of(r: dict) -> dict:
    return {f: _split(r[f]) if f in MULTI else r[f] for f in
            ("asset_class", "lifecycle", "region", "sector", "content_type", "themes")}


def render_brief(lib: Library, rid: str) -> tuple[str, str]:
    """Markdown for one brief, and its file stem."""
    r = lib.record(rid)
    b = lib.briefs[rid]
    t = tags_of(r)
    lines = [
        f"# {r['title']}",
        "",
        f"**{r['publisher']}** · published {r['published']} · {b['authors']}  ",
        f"Source: <{r['url']}> · checked {r['checked_on']} · library id `{rid}`",
        "",
        "## Key takeaway",
        "",
        b["takeaway"].strip(),
        "",
        "## Data points",
        "",
    ]
    for i, p in enumerate(b["points"], start=1):
        lines.append(f"{i}. {p['text']} *(Where: {p['where']})*")
    lines += ["", "## So what for a consultant", ""]
    lines += [f"- {s}" for s in b["so_what"]]
    lines += ["", "## Tags", "",
              "| Field | Value |", "|---|---|",
              f"| Asset class | {t['asset_class']} |",
              f"| Lifecycle | {', '.join(t['lifecycle'])} |",
              f"| Region | {t['region']} |",
              f"| Sector | {', '.join(t['sector'])} |",
              f"| Content type | {t['content_type']} |",
              f"| Themes | {', '.join(t['themes']) or '–'} |",
              "", "_Figures are quoted from the source page above. The report itself is not stored in this repository._", ""]
    return "\n".join(lines), r["file_stem"]


def chunks(lib: Library) -> list[dict]:
    """Retrieval units: each data point, takeaway and so-what line of every brief,
    plus the one-line takeaway of every indexed report."""
    out = []
    for rid, b in lib.briefs.items():
        r = lib.record(rid)
        base = {"doc": rid, "publisher": r["publisher"], "title": r["title"], "published": r["published"], "url": r["url"]}
        out.append({**base, "id": f"{rid}-T", "kind": "takeaway", "where": "Key takeaway (brief)", "text": " ".join(b["takeaway"].split())})
        for i, p in enumerate(b["points"], start=1):
            out.append({**base, "id": f"{rid}-P{i}", "kind": "data", "where": p["where"], "text": p["text"]})
        for i, s in enumerate(b["so_what"], start=1):
            out.append({**base, "id": f"{rid}-S{i}", "kind": "so_what", "where": "So what (analyst note)", "text": s})
    return out


def coverage(lib: Library, rows: str = "asset_class", cols: str = "lifecycle") -> dict:
    """Counts of briefs and queued reports per cell, to show where the library is thin."""
    rv, cv = lib.tax.values(rows), lib.tax.values(cols)
    grid = {a: {c: {"brief": 0, "queue": 0} for c in cv} for a in rv}
    for r in lib.index.to_dict(orient="records"):
        rs = _split(r[rows]) if rows in MULTI else [r[rows]]
        cs = _split(r[cols]) if cols in MULTI else [r[cols]]
        for a in rs:
            for c in cs:
                if a in grid and c in grid[a]:
                    grid[a][c][r["status"]] += 1
    gaps = [{"row": a, "col": c} for a in rv for c in cv if grid[a][c]["brief"] == 0]
    return {"rows": rv, "cols": cv, "grid": grid, "gaps": gaps, "row_field": rows, "col_field": cols}


def stems_valid(lib: Library) -> list[str]:
    return [s for s in lib.index.file_stem if not stem_is_valid(s)]
