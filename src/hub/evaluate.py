"""Score the assistant on a gold question set: answer correct, citation correct, abstention correct."""
from __future__ import annotations

import csv
from pathlib import Path

from .search import Index


def run(index: Index, questions_csv: Path) -> dict:
    rows = list(csv.DictReader(open(questions_csv)))
    results = []
    for q in rows:
        a = index.answer(q["question"])
        answerable = q["answerable"] == "yes"
        if answerable:
            cited = a["citations"][0]["doc"] if a["citations"] else ""
            ans_ok = a["answered"] and q["expected_text"].lower() in a["answer"].lower()
            cite_ok = a["answered"] and cited == q["expected_doc"]
            abstain_ok = a["answered"]
        else:
            cited, ans_ok, cite_ok = "", not a["answered"], not a["answered"]
            abstain_ok = not a["answered"]
        results.append({"qid": q["qid"], "question": q["question"], "answerable": q["answerable"],
                        "expected_doc": q["expected_doc"], "expected_text": q["expected_text"],
                        "answered": a["answered"], "answer": a["answer"], "cited_doc": cited,
                        "cited_where": a["citations"][0]["where"] if a["citations"] else "",
                        "answer_correct": ans_ok, "citation_correct": cite_ok, "abstention_correct": abstain_ok})
    ans = [r for r in results if r["answerable"] == "yes"]
    una = [r for r in results if r["answerable"] == "no"]
    summary = {
        "questions": len(results), "answerable": len(ans), "unanswerable": len(una),
        "answer_accuracy": sum(r["answer_correct"] for r in ans) / max(len(ans), 1),
        "citation_accuracy": sum(r["citation_correct"] for r in ans) / max(len(ans), 1),
        "abstained_correctly": sum(r["abstention_correct"] for r in una) / max(len(una), 1),
        "false_abstentions": sum(not r["answered"] for r in ans),
        "overall": sum(r["answer_correct"] and r["citation_correct"] for r in results) / max(len(results), 1),
    }
    return {"summary": summary, "results": results}


def write(ev: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    keys = list(ev["results"][0].keys())
    with open(out_dir / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(ev["results"])
    s = ev["summary"]
    lines = ["# Evaluation", "", f"{s['questions']} questions: {s['answerable']} answerable from the library, "
             f"{s['unanswerable']} deliberately not covered (to test the 'I don't know' rule).", "",
             "| Measure | Result |", "|---|---|",
             f"| Answer contains the expected figure | {s['answer_accuracy']:.0%} |",
             f"| Citation points to the right report | {s['citation_accuracy']:.0%} |",
             f"| Says 'I don't know' when the library has no answer | {s['abstained_correctly']:.0%} |",
             f"| Refused a question it could have answered | {s['false_abstentions']} |",
             f"| Overall (answer and citation right, or correct refusal) | {s['overall']:.0%} |", "",
             "| Q | Question | Expected | Got | Answer | Citation | |", "|---|---|---|---|---|---|---|"]
    for r in ev["results"]:
        ok = r["answer_correct"] and r["citation_correct"]
        lines.append(f"| {r['qid']} | {r['question']} | {r['expected_doc'] or 'I don’t know'} | "
                     f"{r['cited_doc'] or ('I don’t know' if not r['answered'] else '')} | "
                     f"{'✓' if r['answer_correct'] else '✗'} | {'✓' if r['citation_correct'] else '✗'} | {'' if ok else 'review'} |")
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n")
