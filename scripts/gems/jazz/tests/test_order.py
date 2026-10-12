from scripts.gems.jazz.order import order_picks
from scripts.recs.build_recommendations import build_context

PROFILE = {
    "artists": [
        {"name": "Grant Green", "norm": "grant green", "score": 100.0, "rank": 1},
        {"name": "Curtis Fuller", "norm": "curtis fuller", "score": 10.0, "rank": 2},
    ],
    "labels": [{"name": "Blue Note", "count": 8}],
    "styles": [],
}
LASTFM = {"similar": {}, "artist_tags": {}}


def _ctx():
    return build_context(PROFILE, LASTFM, {}, {})


def _cand(artist, title, have=1000, labels=None, credits=None):
    return {"artist": artist, "title": title, "have": have, "labels": labels or [], "credits": credits or []}


def test_loved_artist_ranks_first():
    out = order_picks([_cand("Nobody", "X"), _cand("Grant Green", "Y")], _ctx())
    assert [c["artist"] for c in out] == ["Grant Green", "Nobody"]


def test_label_affinity_beats_none():
    out = order_picks([_cand("A", "X"), _cand("B", "Y", labels=["Blue Note"])], _ctx())
    assert out[0]["artist"] == "B"


def test_tie_breaks_on_fewer_owners():
    out = order_picks([_cand("A", "X", have=4000), _cand("B", "Y", have=900)], _ctx())
    assert out[0]["artist"] == "B"


def test_cap_three_per_artist_across_spellings():
    cands = [_cand("Pat Metheny Group", f"T{i}") for i in range(2)] + [
        _cand("Pat Metheny", f"U{i}") for i in range(3)
    ]
    out = order_picks(cands, _ctx())
    assert len(out) == 3


def test_affinity_field_added():
    out = order_picks([_cand("Grant Green", "Y")], _ctx())
    assert out[0]["affinity"] > 0


def test_top_sideman_credit_outranks_no_credits():
    credits = [{"name": "Curtis Fuller", "role": "Trombone"}]
    out = order_picks([_cand("A", "X"), _cand("B", "Y", credits=credits)], _ctx())
    assert out[0]["artist"] == "B"
    assert out[0]["affinity"] > out[1]["affinity"]
