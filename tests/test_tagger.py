from hub import library, tagger, taxonomy


def test_secondaries_title():
    tax = taxonomy.load()
    s = tagger.suggest(tax, "Global Secondary Market Review: continuation vehicles and LP-led volume")["tags"]
    assert s["asset_class"] == "Secondaries" and "Continuation vehicles" in s["themes"]


def test_india_title():
    tax = taxonomy.load()
    s = tagger.suggest(tax, "India Venture Capital Report 2026")["tags"]
    assert s["region"] == "India" and s["asset_class"] == "Growth & VC" and s["content_type"] == "Annual report"


def test_agreement_floor():
    tax = taxonomy.load()
    a = tagger.agreement(tax, library.load(tax).index.to_dict(orient="records"))
    assert a["region"] >= 0.85 and a["asset_class"] >= 0.7
