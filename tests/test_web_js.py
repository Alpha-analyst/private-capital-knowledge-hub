"""web/search.js must answer and tag exactly like the Python engine."""
import csv
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hub import library, search, tagger, taxonomy

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def test_js_matches_python():
    tax = taxonomy.load()
    lib = library.load(tax)
    chunks = library.chunks(lib)
    idx = search.Index(chunks)
    qs = [r["question"] for f in ("questions.csv", "holdout_questions.csv") for r in csv.DictReader(open(ROOT / "eval" / f))]
    qs += ["what did mckinsey say about dpi", "PE fundraising in India", "", "Q3 2026 exits"]
    titles = [r["title"] for r in lib.index.to_dict(orient="records")]
    cfg = {"stop": sorted(search.STOP), "syn": search.SYN, "irregular": search.IRREGULAR, "kind_weight": search.KIND_WEIGHT,
           "k1": search.K1, "b": search.B, "min_coverage": search.MIN_COVERAGE}
    payload = {"cfg": cfg, "chunks": chunks, "qs": qs, "titles": titles, "tax": {"fields": tax.fields}}
    script = """
    const {make} = require(process.argv[1]); const p = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    const S = make(p.cfg); const idx = new S.Index(p.chunks);
    const ans = p.qs.map(q => { const a = idx.answer(q); return [a.answered, a.answer, a.citations.map(c => c.id), a.hits.map(h => h.id)]; });
    const tags = p.titles.map(t => S.suggest(p.tax, t, '').tags);
    console.log(JSON.stringify({ans, tags}));"""
    out = subprocess.run(["node", "-e", script, str(ROOT / "web" / "search.js")], input=json.dumps(payload),
                         capture_output=True, text=True, check=True)
    js = json.loads(out.stdout)
    for q, j in zip(qs, js["ans"]):
        p = idx.answer(q)
        assert [p["answered"], p["answer"], [p["hits"][0]["id"]] if p["answered"] else [], [h["id"] for h in p["hits"]]] == j, q
    for t, j in zip(titles, js["tags"]):
        assert tagger.suggest(tax, t)["tags"] == j, t
