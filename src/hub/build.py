"""Build every output: rendered briefs, Excel index, evaluation, and the web app's data."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import evaluate, library, search, tagger, taxonomy

NAVY = "1B2A41"


def write_xlsx(lib: library.Library, cov: dict, path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Library index"
    cols = ["id", "file_stem", "title", "publisher", "published", "status", "asset_class", "lifecycle", "region",
            "sector", "content_type", "themes", "takeaway", "url", "checked_on", "note"]
    widths = [8, 48, 50, 18, 11, 8, 14, 34, 13, 22, 15, 26, 70, 40, 11, 40]
    for i, (c, w) in enumerate(zip(cols, widths), start=1):
        cell = ws.cell(row=1, column=i, value=c)
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=NAVY)
        ws.column_dimensions[get_column_letter(i)].width = w
    for r, rec in enumerate(lib.index[cols].to_dict(orient="records"), start=2):
        for i, c in enumerate(cols, start=1):
            cell = ws.cell(row=r, column=i, value=rec[c])
            cell.alignment = Alignment(wrap_text=c in ("title", "takeaway", "note"), vertical="top")
        ws.cell(row=r, column=6).fill = PatternFill("solid", fgColor="DDF0E3" if rec["status"] == "brief" else "FFF1CC")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(lib.index) + 1}"
    ws2 = wb.create_sheet("Coverage")
    ws2["A1"] = "Briefs (and queued reports) by asset class × lifecycle. Empty brief cells are capture gaps."
    ws2["A1"].font = Font(bold=True)
    for j, c in enumerate(cov["cols"], start=2):
        ws2.cell(row=3, column=j, value=c).font = Font(bold=True)
        ws2.column_dimensions[get_column_letter(j)].width = 18
    ws2.column_dimensions["A"].width = 16
    for i, a in enumerate(cov["rows"], start=4):
        ws2.cell(row=i, column=1, value=a).font = Font(bold=True)
        for j, c in enumerate(cov["cols"], start=2):
            g = cov["grid"][a][c]
            cell = ws2.cell(row=i, column=j, value=f"{g['brief']} brief · {g['queue']} queued")
            cell.fill = PatternFill("solid", fgColor="DDF0E3" if g["brief"] else ("FFF1CC" if g["queue"] else "FBDADA"))
    ws3 = wb.create_sheet("Taxonomy")
    for j, h in enumerate(["field", "value", "definition", "example 1", "example 2"], start=1):
        ws3.cell(row=1, column=j, value=h).font = Font(bold=True)
    r = 2
    for f in taxonomy.FIELDS:
        for v, d in lib.tax.fields[f]["values"].items():
            ex = d.get("examples", []) + ["", ""]
            for j, val in enumerate([f, v, d["definition"], ex[0], ex[1]], start=1):
                ws3.cell(row=r, column=j, value=val)
            r += 1
    for col, w in zip("ABCDE", (14, 22, 70, 40, 40)):
        ws3.column_dimensions[col].width = w
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def write_taxonomy_md(tax: taxonomy.Taxonomy, path: Path) -> None:
    out = ["# Taxonomy guide", "",
           "How to tag a report in the private capital knowledge hub. Generated from `taxonomy.yaml`; edit that file, then run `python -m hub build`.", "",
           "## How to tag a new document", "",
           "1. Pick one **asset class**. If the report covers three or more evenly, use Multi-asset.",
           "2. Pick every **lifecycle** stage that has at least one figure or a section in the report.",
           "3. Pick one **region**: the narrowest one that covers the whole report.",
           "4. Add **sectors** only when the report singles them out; otherwise Cross-sector.",
           "5. Add **themes** only when a theme is a section, not a passing mention.",
           f"6. Name the file `{tax.naming['pattern']}`.",
           "7. Add a row to `index/library_index.csv` with status `queue`. Write a brief before switching it to `brief`.", "",
           "### Naming rules", ""] + [f"- {r}" for r in tax.naming["rules"]] + ["",
           "Asset codes: " + ", ".join(f"{k} = `{v}`" for k, v in tax.asset_codes.items()),
           "", "Region codes: " + ", ".join(f"{k} = `{v}`" for k, v in tax.region_codes.items()), ""]
    for f in taxonomy.FIELDS:
        spec = tax.fields[f]
        out += [f"## {f.replace('_', ' ').capitalize()} ({'one or more values' if spec['multi'] else 'exactly one value'})", "",
                "| Value | Definition | Example 1 | Example 2 |", "|---|---|---|---|"]
        for v, d in spec["values"].items():
            ex = d.get("examples", []) + ["", ""]
            out.append(f"| **{v}** | {d['definition']} | {ex[0]} | {ex[1]} |")
        out.append("")
    path.write_text("\n".join(out))


def main(root: Path = taxonomy.ROOT) -> dict:
    tax = taxonomy.load(root)
    lib = library.load(tax, root)
    if lib.problems:
        raise SystemExit("Index problems:\n" + "\n".join(lib.problems))
    briefs_dir = root / "briefs"
    for old in briefs_dir.glob("*.md"):
        old.unlink()
    brief_files = {}
    for rid in lib.briefs:
        md, stem = library.render_brief(lib, rid)
        (briefs_dir / f"{stem}.md").write_text(md)
        brief_files[rid] = {"file": f"briefs/{stem}.md", "markdown": md}
    chunks = library.chunks(lib)
    idx = search.Index(chunks)
    evals = {name: evaluate.run(idx, root / "eval" / f"{name}.csv") for name in ("questions", "holdout_questions")}
    evaluate.write(evals["questions"], root / "eval" / "tuning")
    evaluate.write(evals["holdout_questions"], root / "eval" / "holdout")
    cov = library.coverage(lib, "asset_class", "lifecycle")
    cov_region = library.coverage(lib, "region", "asset_class")
    write_xlsx(lib, cov, root / "index" / "library_index.xlsx")
    write_taxonomy_md(tax, root / "taxonomy" / "taxonomy.md")
    records = lib.index.to_dict(orient="records")
    agreement = tagger.agreement(tax, records)
    data = {
        "generated": date.today().isoformat(),
        "index": records,
        "briefs": {rid: {**b, **brief_files[rid]} for rid, b in lib.briefs.items()},
        "chunks": chunks,
        "taxonomy": {"fields": tax.fields, "naming": tax.naming, "asset_codes": tax.asset_codes, "region_codes": tax.region_codes},
        "coverage": cov, "coverage_region": cov_region,
        "eval": {k: {"summary": v["summary"], "results": [{kk: vv for kk, vv in r.items()} for r in v["results"]]}
                 for k, v in evals.items()},
        "tagger_agreement": agreement,
        "search_config": {"stop": sorted(search.STOP), "syn": search.SYN, "irregular": search.IRREGULAR,
                          "kind_weight": search.KIND_WEIGHT, "k1": search.K1, "b": search.B, "min_coverage": search.MIN_COVERAGE},
    }
    out = root / "web" / "data" / "hub.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1, allow_nan=False))
    return {"briefs": len(brief_files), "index": len(records), "chunks": len(chunks),
            "eval": {k: v["summary"] for k, v in evals.items()}, "tagger": agreement, "gaps": len(cov["gaps"])}
