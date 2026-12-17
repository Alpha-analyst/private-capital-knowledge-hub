"""Command line for the private capital knowledge hub.

  python -m hub build                      # briefs, Excel index, evaluation, web data
  python -m hub ask "What was DPI in 2025?"  [--pdfs library/] [--llm]
  python -m hub tag "Report title" [--file report.pdf]
  python -m hub validate
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import build, library, llm, search, tagger, taxonomy


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hub", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("validate")
    a = sub.add_parser("ask")
    a.add_argument("question")
    a.add_argument("--pdfs", type=Path, help="folder of your own downloaded reports, named PC001_*.pdf")
    a.add_argument("--llm", action="store_true", help="write the answer with Claude (needs ANTHROPIC_API_KEY, HUB_CLAUDE_MODEL)")
    t = sub.add_parser("tag")
    t.add_argument("title")
    t.add_argument("--file", type=Path, help="PDF or text file to read for keywords")
    args = ap.parse_args(argv)

    tax = taxonomy.load()
    if args.cmd == "build":
        print(json.dumps(build.main(), indent=2))
        return 0
    lib = library.load(tax)
    if args.cmd == "validate":
        probs = lib.problems + [f"bad file stem: {s}" for s in library.stems_valid(lib)]
        print("\n".join(probs) or f"OK: {len(lib.index)} records, {len(lib.briefs)} briefs, all tags valid")
        return 1 if probs else 0
    if args.cmd == "ask":
        chunks = library.chunks(lib)
        if args.pdfs:
            from .ingest import pdf_chunks
            lookup = {r["id"]: r for r in lib.index.to_dict(orient="records")}
            chunks += pdf_chunks(args.pdfs, lookup)
        idx = search.Index(chunks)
        res = idx.answer(args.question)
        if args.llm and res["answered"] and llm.available():
            print(llm.answer(args.question, res["hits"]))
        else:
            print(res["answer"])
        for c in res["citations"]:
            print(f"  Source: {c['doc']} · {c['publisher']} · {c['title']} · {c['where']}\n  {c['url']}")
        for r in res.get("related", []):
            print(f"  Related: {r['doc']} ({r['publisher']}): {r['text']}")
        return 0
    if args.cmd == "tag":
        body = ""
        if args.file:
            if args.file.suffix.lower() == ".pdf":
                import pdfplumber
                with pdfplumber.open(args.file) as d:
                    body = " ".join((p.extract_text() or "") for p in d.pages[:10])
            else:
                body = args.file.read_text()
        s = tagger.suggest(tax, args.title, body)["tags"]
        for f, v in s.items():
            print(f"{f:13} {', '.join(v) if isinstance(v, list) else v}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
