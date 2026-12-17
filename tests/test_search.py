from pathlib import Path

import pytest

from hub import evaluate, library, search, taxonomy

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def idx():
    return search.Index(library.chunks(library.load(taxonomy.load())))


def test_answers_with_citation(idx):
    a = idx.answer("What was the median buyout purchase multiple in 2025?")
    assert a["answered"] and "11.8x" in a["answer"]
    assert a["citations"][0]["doc"] == "PC006" and "Exhibit 3" in a["citations"][0]["where"]


def test_says_i_dont_know_for_unknown_firm(idx):
    a = idx.answer("What was Blackstone's fundraising in 2025?")
    assert not a["answered"] and a["answer"].startswith("I don't know")
    assert "blackstone" in a["answer"]


def test_verb_forms_match(idx):
    assert search.tokens("fell") == search.tokens("fall") == ["fall"]


def test_holdout_quality_floor(idx):
    s = evaluate.run(idx, ROOT / "eval" / "holdout_questions.csv")["summary"]
    assert s["abstained_correctly"] == 1.0
    assert s["false_abstentions"] == 0
    assert s["overall"] >= 0.8


def test_tuning_set(idx):
    s = evaluate.run(idx, ROOT / "eval" / "questions.csv")["summary"]
    assert s["overall"] >= 0.95
