from faithcheckai.claims import split_claims


def test_splits_sentences():
    claims = split_claims("Hello world. This is a test!")
    assert [c.text for c in claims] == ["Hello world.", "This is a test!"]
    assert [c.index for c in claims] == [0, 1]


def test_empty_string():
    assert split_claims("") == []
    assert split_claims("   ") == []


def test_single_sentence_no_split():
    claims = split_claims("Just one claim")
    assert len(claims) == 1
    assert claims[0].text == "Just one claim"
