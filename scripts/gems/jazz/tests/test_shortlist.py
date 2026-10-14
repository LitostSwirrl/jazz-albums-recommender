from scripts.gems.jazz.shortlist import not_owned, shortlist
from scripts.recs import common
from scripts.recs.build_recommendations import build_context

CTX = build_context({"artists": [], "labels": [], "styles": []}, {"similar": {}, "artist_tags": {}}, {}, {})


def _c(artist, title, url=None, have=900, formats=("LP", "Album"), genres=("Jazz",)):
    c = {"artist": artist, "title": title, "have": have, "formats": list(formats), "genres": list(genres), "labels": [], "credits": []}
    if url:
        c["spotify_url"] = url
    return c


def test_owned_by_key_or_spotify_id_is_dropped():
    c = _c("Grant Green", "Idle Moments", "https://open.spotify.com/album/AAAAAAAAAAAAAAAAAAAAAA")
    assert not not_owned(c, {common.norm_key("Grant Green", "Idle Moments")}, set(), "spotify_url")
    assert not not_owned(c, set(), {"AAAAAAAAAAAAAAAAAAAAAA"}, "spotify_url")
    assert not_owned(c, set(), set(), "spotify_url")
    assert not_owned(_c("A", "X"), set(), {"AAAAAAAAAAAAAAAAAAAAAA"}, "spotify_url")


def test_shortlist_rejects_non_album_and_non_jazz():
    single = _c("A", "X", formats=("Single",))
    funk = _c("B", "Y", genres=("Funk / Soul",))
    assert shortlist([single, funk], CTX, set()) == []


def test_shortlist_drops_owned_by_key():
    owned = _c("Grant Green", "Idle Moments")
    keep = _c("Other", "Thing")
    out = shortlist([owned, keep], CTX, {common.norm_key("Grant Green", "Idle Moments")})
    assert [c["title"] for c in out] == ["Thing"]


def test_limit_truncates_after_ordering_and_cap_three_per_artist():
    cands = [_c("Solo", f"T{i}", have=100 + i) for i in range(4)] + [_c(f"Other{i}", "Z", have=2000 + i) for i in range(2)]
    out = shortlist(cands, CTX, set())
    assert [c["artist"] for c in out].count("Solo") == 3
    assert len(out) == 5
    assert len(shortlist(cands, CTX, set(), limit=2)) == 2
    assert all("affinity" in c for c in out)
