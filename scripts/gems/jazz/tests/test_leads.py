from scripts.gems.jazz.leads import lead, merge_leads


def test_merge_joins_same_album_across_sources():
    a = [lead("Clifford Jordan", "Glass Bead Games", "bandcamp_daily", "https://x/1")]
    b = [lead("Clifford Jordan", "Glass Bead Games (Remastered)", "sideman", "https://x/2", "note")]
    merged = merge_leads(a, b)
    assert len(merged) == 1
    assert [e["source"] for e in merged[0]["evidence"]] == ["bandcamp_daily", "sideman"]


def test_merge_drops_duplicate_evidence():
    a = [lead("A", "T", "reddit_gem", "https://r/1")]
    merged = merge_leads(a, a)
    assert len(merged[0]["evidence"]) == 1


def test_merge_skips_blank_artist_or_title():
    assert merge_leads([lead("", "T", "s", "u"), lead("A", "  ", "s", "u")]) == []


def test_merge_does_not_mutate_inputs():
    a = [lead("A", "T", "s", "u1")]
    merge_leads(a, [lead("A", "T", "s", "u2")])
    assert len(a[0]["evidence"]) == 1
