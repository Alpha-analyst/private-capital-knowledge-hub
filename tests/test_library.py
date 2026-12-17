import pytest

from hub import library, taxonomy


@pytest.fixture(scope="module")
def lib():
    return library.load(taxonomy.load())


def test_index_is_clean(lib):
    assert lib.problems == []
    assert len(lib.index) == 33
    assert (lib.index.status == "brief").sum() == len(lib.briefs) == 12


def test_file_names_follow_convention(lib):
    assert library.stems_valid(lib) == []
    assert lib.record("PC001")["file_stem"] == "2026-02_BAIN_BO_GLB_global-private-equity-report-2026"


def test_bad_tag_is_caught(lib):
    errs = lib.tax.validate({"asset_class": ["Hedge funds"], "lifecycle": ["Fundraising"], "region": ["Global"],
                             "sector": ["Cross-sector"], "content_type": ["Outlook"], "themes": []})
    assert any("Hedge funds" in e for e in errs)


def test_queued_reports_carry_no_unchecked_takeaway(lib):
    q = lib.index[lib.index.status == "queue"]
    assert (q.takeaway == "").all()


def test_every_brief_point_names_where_it_came_from(lib):
    for b in lib.briefs.values():
        assert 4 <= len(b["points"]) <= 7
        assert all(p["where"].strip() for p in b["points"])


def test_coverage_finds_gaps(lib):
    cov = library.coverage(lib)
    assert cov["grid"]["Buyout"]["Deals & deployment"]["brief"] >= 4
    assert {"row": "Secondaries", "col": "Fundraising"} in cov["gaps"]
