import dataclasses
import json

import pytest

from scripts.gems.jazz import pick
from scripts.gems.sites import SITES

URL = "https://open.spotify.com/album/" + "a" * 22


def base():
    c = {
        "master_id": 1, "artist": "Alpha", "title": "One", "year": 1970,
        "styles": ["Hard Bop"], "formats": ["Vinyl", "LP"], "labels": ["L"],
    }
    record = {"status": "ok", "is_original_album": True, "origin_country": "US", "original_year": 1969, "original_label": "Orig"}
    check = {"verdict": "pass"}
    keep = [{"i": 0}, {"i": 1}, {"i": 2}]
    match = {"url": URL}
    return c, record, check, keep, match


def run(**over):
    c, record, check, keep, match = base()
    args = {"c": c, "record": record, "check": check, "keep": keep, "match": match, "exclusions": {}, "owned_keys": set(), "owned_ids": set()}
    args.update(over)
    return pick.reason(**args)


def test_passes_when_everything_holds():
    assert run() is None


def test_no_facts():
    assert run(record=None) == "no facts"


def test_status_not_ok():
    c, record, *_ = base()
    assert run(record={**record, "status": "rejected"}) == "status rejected"


def test_excluded():
    assert run(exclusions={"1": "why"}) == "excluded"


@pytest.mark.parametrize("check", [{}, {"verdict": "fail"}, {"verdict": None}])
def test_second_pass(check):
    assert run(check=check) == "second pass"


@pytest.mark.parametrize("verdict", ["pass", "fix"])
def test_second_pass_accepts_pass_and_fix(verdict):
    assert run(check={"verdict": verdict}) is None


def test_not_original():
    c, record, *_ = base()
    assert run(record={**record, "is_original_album": False}) == "not original"
    assert run(record={**record, "is_original_album": "yes"}) == "not original"


@pytest.mark.parametrize("fmt", ["Unofficial Release", "DVD", "DVD-Video"])
def test_format(fmt):
    c, *_ = base()
    assert run(c={**c, "formats": ["Vinyl", fmt]}) == "format"


def test_under_three_usable_facts():
    assert run(keep=[{"i": 0}, {"i": 1}]) == "under 3 usable facts"


@pytest.mark.parametrize(
    "match",
    [None, {}, {"url": "https://open.spotify.com/album/short"}, {"url": "https://open.spotify.com/artist/" + "a" * 22}, {"url": URL + "x"}, {"url": "http://open.spotify.com/album/" + "a" * 22}],
)
def test_no_spotify_match(match):
    assert run(match=match) == "no Spotify match"


def test_owned_by_title_key():
    from scripts.recs import common

    c, *_ = base()
    assert run(owned_keys={common.norm_key("Alpha", "One")}) == "owned"


def test_owned_by_spotify_id():
    assert run(owned_ids={"a" * 22}) == "owned"


def test_no_year():
    c, record, *_ = base()
    assert run(c={**c, "year": None}, record={**record, "original_year": None}) == "no year"
    assert run(c={**c, "year": "1970"}, record={**record, "original_year": "1969"}) == "no year"
    assert run(c={**c, "year": None}) is None
    assert run(record={**record, "original_year": None}) is None


def test_reasons_are_checked_in_order():
    c, record, *_ = base()
    assert run(record={**record, "status": "rejected"}, exclusions={"1": "x"}) == "status rejected"
    assert run(exclusions={"1": "x"}, check={}) == "excluded"
    assert run(check={}, keep=[]) == "second pass"


def stage(monkeypatch, tmp_path):
    site = dataclasses.replace(SITES["jazz"], cache=tmp_path / "cache", out=tmp_path / "out", catalog=tmp_path / "data" / "albums.json")
    recs = tmp_path / "recs"
    for d in (site.cache, site.out, recs):
        d.mkdir()
    monkeypatch.setitem(SITES, "jazz", site)
    monkeypatch.setattr(pick, "RECS_CACHE", recs)
    write(recs / "taste_profile.json", {"owned": {"norm_keys": [], "spotify_album_ids": []}})
    write(site.out / "quote_check.json", {})
    write(site.cache / "spotify.json", {"matches": {}})
    return site


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))


def add(site, mid, artist, year=1970, original_year=None, title=None, ok=True, spotify=True):
    entry = {"master_id": mid, "artist": artist, "title": title or f"T{mid}", "year": year, "styles": ["Hard Bop"], "formats": ["Vinyl"], "labels": ["L"]}
    record = {"status": "ok", "is_original_album": True, "origin_country": "US", "original_year": original_year, "original_label": "Orig", "facts": [{"claim": f"c{i}", "source_url": "u"} for i in range(3)]}
    write(site.out / "facts" / f"{mid}.json", record)
    write(site.out / "facts" / f"{mid}.check.json", {"verdict": "pass", "fields": {}, "facts": [{"index": i, "result": "pass"} for i in range(3)]})
    quotes = json.loads((site.out / "quote_check.json").read_text())
    quotes[str(mid)] = [{"index": i, "status": "verbatim"} for i in range(3)]
    write(site.out / "quote_check.json", quotes)
    if spotify:
        sp = json.loads((site.cache / "spotify.json").read_text())
        sp["matches"][str(mid)] = {"url": "https://open.spotify.com/album/" + f"{mid:022d}"}
        write(site.cache / "spotify.json", sp)
    return entry


def read_picks(site):
    return json.loads((site.out / "picks.json").read_text())


def test_main_cap_three_per_artist(monkeypatch, tmp_path, capsys):
    site = stage(monkeypatch, tmp_path)
    short = [add(site, m, "Miles Davis") for m in (1, 2, 3, 4)] + [add(site, 5, "Miles Davis Group")] + [add(site, 6, "Other")]
    write(site.out / "shortlist.json", short)
    pick.main()
    assert [p["master_id"] for p in read_picks(site)] == [1, 2, 3, 6]
    out = capsys.readouterr().out
    assert "shortlist 6" in out and "eligible 6" in out and "picked 4" in out and "max per artist 3" in out


def test_main_order_and_fields(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    short = [add(site, 9, "Zed", year=1980), add(site, 3, "Amy", year=1971, original_year=1969)]
    write(site.out / "shortlist.json", short)
    pick.main()
    picks = read_picks(site)
    assert [p["master_id"] for p in picks] == [9, 3]
    assert picks[1]["original_year"] == 1969
    assert picks[0]["original_year"] == 1980
    assert picks[0]["spotify_url"] == "https://open.spotify.com/album/" + f"{9:022d}"
    assert picks[0]["origin_country"] == "US" and picks[0]["original_label"] == "Orig" and picks[0]["usable_facts"] == 3
    assert picks[0]["title"] == "T9"


def test_main_drops_are_counted_and_missing_exclusions_file_is_fine(monkeypatch, tmp_path, capsys):
    site = stage(monkeypatch, tmp_path)
    short = [add(site, 1, "A"), add(site, 2, "B", spotify=False), {"master_id": 3, "artist": "C", "title": "T3", "year": 1970, "styles": [], "formats": [], "labels": []}]
    write(site.out / "shortlist.json", short)
    pick.main()
    assert [p["master_id"] for p in read_picks(site)] == [1]
    out = capsys.readouterr().out
    assert "no Spotify match" in out and "no facts" in out


def test_main_excludes_and_owned(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    short = [add(site, 1, "A"), add(site, 2, "B"), add(site, 3, "C")]
    write(site.out / "shortlist.json", short)
    write(site.out / "exclusions.json", {"1": "bad"})
    write(tmp_path / "recs" / "taste_profile.json", {"owned": {"norm_keys": [], "spotify_album_ids": [f"{2:022d}"]}})
    pick.main()
    assert [p["master_id"] for p in read_picks(site)] == [3]
