"""Turn your own downloaded PDFs into page-level chunks for the same search engine.

The reports are copyrighted, so they stay in library/ on your machine (git-ignored).
Name each file with its library id first, for example `PC001_bain-gper-2026.pdf`,
so every answer can cite the report and the page."""
from __future__ import annotations

import re
from pathlib import Path


def pdf_chunks(folder: Path, index_lookup: dict) -> list[dict]:
    import pdfplumber  # optional dependency

    out = []
    for pdf in sorted(folder.glob("*.pdf")):
        m = re.match(r"(PC\d{3})", pdf.name)
        rid = m.group(1) if m else pdf.stem
        meta = index_lookup.get(rid, {"publisher": "Unknown", "title": pdf.stem, "published": "", "url": ""})
        with pdfplumber.open(pdf) as doc:
            for n, page in enumerate(doc.pages, start=1):
                text = " ".join((page.extract_text() or "").split())
                for j, part in enumerate(_split(text, 900)):
                    out.append({"doc": rid, "publisher": meta["publisher"], "title": meta["title"],
                                "published": meta["published"], "url": meta["url"], "id": f"{rid}-p{n}-{j}",
                                "kind": "pdf", "where": f"page {n}", "text": part})
    return out


def _split(text: str, size: int) -> list[str]:
    if not text:
        return []
    sents = re.split(r"(?<=[.!?])\s+", text)
    parts, cur = [], ""
    for s in sents:
        if len(cur) + len(s) > size and cur:
            parts.append(cur.strip())
            cur = ""
        cur += s + " "
    if cur.strip():
        parts.append(cur.strip())
    return parts
