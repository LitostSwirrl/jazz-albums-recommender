import dataclasses
import json
from collections import Counter

import pytest
import requests

from scripts.gems import harvest, score
from scripts.gems.sites import SITES
from scripts.recs import common


def test_fixed_cutoff_only_for_jazz():
    assert SITES["jazz"].fixed_cutoff == 1000
    assert SITES["funk"].fixed_cutoff is None


def test_funk_site_reproduces_current_constants():
    funk = SITES["funk"]
    assert funk.styles == tuple(harvest.STYLES)
    assert funk.labels == tuple(harvest.LABELS)
    assert funk.cache == harvest.OUT.parent
    assert funk.genre is None and funk.leads is None


def test_jazz_site_is_separate():
    jazz = SITES["jazz"]
    assert jazz.cache.name == "jazz"
    assert jazz.genre == "Jazz"
    assert "Strata-East" in jazz.labels and "BBE" in jazz.labels
    assert jazz.catalog.parts[-3:] == ("jazz", "data", "albums.json")


def test_site_families():
    assert "Boogie" in SITES["funk"].family
    assert SITES["jazz"].family == frozenset(SITES["jazz"].styles)


def test_jazz_genre_filter():
    assert harvest.passes_genre({"genres": ["Jazz", "Funk / Soul"]}, "Jazz")
    assert not harvest.passes_genre({"genres": ["Funk / Soul"]}, "Jazz")
    assert harvest.passes_genre({"genres": []}, None)


def test_merge_unions_evidence():
    pool = {}
    a = {"master_id": 1, "sources": ["style:Hard Bop"], "evidence": [{"source": "sideman", "url": "u1", "note": ""}]}
    b = {"master_id": 1, "sources": ["label:BBE"], "evidence": [{"source": "sideman", "url": "u1", "note": ""}, {"source": "bandcamp_daily", "url": "u2", "note": ""}]}
    harvest.merge(pool, [a])
    harvest.merge(pool, [b])
    assert len(pool) == 1
    assert sorted(e["url"] for e in pool[1]["evidence"]) == ["u1", "u2"]
    assert pool[1]["sources"] == ["label:BBE", "style:Hard Bop"]


def make_entry(master_id, artist, title, have=1000, genres=("Jazz",), year=1970, styles=("Hard Bop",)):
    return {
        "master_id": master_id,
        "artist": artist,
        "title": title,
        "year": year,
        "country": "US",
        "genres": list(genres),
        "styles": list(styles),
        "formats": ["Album"],
        "labels": [],
        "have": have,
        "want": 10,
        "sources": [],
    }


def lead(artist, title, url="u", source="sideman"):
    return {"artist": artist, "title": title, "evidence": [{"source": source, "url": url, "note": ""}]}


def test_harvest_leads_known_resolved_and_rejected(monkeypatch):
    known = make_entry(1, "Known Artist", "Known Album")
    known["sources"] = ["style:Hard Bop"]
    pool = {1: known}
    by_key = {common.norm_key("Known Artist", "Known Album"): known}
    leads = [
        lead("Known Artist", "Known Album", "k1"),
        lead("New Artist", "New Album", "n1", "bandcamp_daily"),
        lead("Ghost Artist", "Ghost Album"),
        lead("Small Artist", "Small Album"),
        lead("Rock Artist", "Rock Album"),
        lead("Error Artist", "Error Album"),
    ]
    resolved = {
        ("New Artist", "New Album"): make_entry(2, "New Artist", "New Album"),
        ("Small Artist", "Small Album"): make_entry(3, "Small Artist", "Small Album", have=100),
        ("Rock Artist", "Rock Album"): make_entry(4, "Rock Artist", "Rock Album", genres=("Rock",)),
    }
    calls = []

    def fake_resolve(artist, title, source):
        calls.append((artist, title, source))
        if artist == "Error Artist":
            raise requests.RequestException("boom")
        entry = resolved.get((artist, title))
        return dict(entry, sources=[source]) if entry else None

    monkeypatch.setattr(harvest, "resolve_master", fake_resolve)
    stats = Counter()
    unresolved = harvest.harvest_leads(leads, "Jazz", pool, by_key, stats)

    assert [c[0] for c in calls] == ["New Artist", "Ghost Artist", "Small Artist", "Rock Artist", "Error Artist"]
    assert calls[0][2] == "lead:bandcamp_daily"
    assert known["sources"] == ["lead:sideman", "style:Hard Bop"]
    assert known["evidence"] == [{"source": "sideman", "url": "k1", "note": ""}]
    assert pool[2]["evidence"] == [{"source": "bandcamp_daily", "url": "n1", "note": ""}]
    assert sorted(pool) == [1, 2]
    assert unresolved == [{"artist": "Ghost Artist", "title": "Ghost Album"}]
    assert dict(stats) == {
        "leads_known": 1,
        "leads_resolved": 1,
        "leads_unresolved": 1,
        "leads_below_floor": 1,
        "leads_not_genre": 1,
        "lead_errors": 1,
    }


def test_harvest_leads_second_lead_for_same_album_is_known(monkeypatch):
    pool = {}
    by_key = {}
    entry = make_entry(2, "New Artist", "New Album")
    monkeypatch.setattr(harvest, "resolve_master", lambda a, t, s: dict(entry, sources=[s]))
    stats = Counter()
    harvest.harvest_leads(
        [lead("New Artist", "New Album", "a"), lead("New Artist", "New Album", "b", "reddit")],
        "Jazz", pool, by_key, stats,
    )
    assert len(pool) == 1
    assert sorted(e["url"] for e in pool[2]["evidence"]) == ["a", "b"]
    assert pool[2]["sources"] == ["lead:reddit", "lead:sideman"]
    assert stats["leads_resolved"] == 1 and stats["leads_known"] == 1


def fake_site(tmp_path, leads_name="leads.json"):
    catalog = tmp_path / "albums.json"
    catalog.write_text(json.dumps([]))
    return dataclasses.replace(
        SITES["jazz"], cache=tmp_path, catalog=catalog, styles=("Hard Bop",), labels=("BBE",),
        leads=tmp_path / leads_name,
    )


def test_harvest_main_applies_genre_to_styles_and_labels_and_writes_site_cache(monkeypatch, tmp_path):
    site = fake_site(tmp_path)
    jazz_style = make_entry(1, "A", "One")
    other_style = make_entry(2, "B", "Two", genres=("Rock",))
    jazz_label = make_entry(3, "C", "Three")
    other_label = make_entry(4, "D", "Four", genres=("Electronic",))
    for e in (jazz_style, other_style):
        e["sources"] = ["style:Hard Bop"]
    by_title = {"Three": jazz_label, "Four": other_label}
    monkeypatch.setitem(SITES, "jazz", site)
    monkeypatch.setattr(common, "load_env", lambda: None)
    monkeypatch.setattr(harvest, "harvest_style", lambda style, stats: [jazz_style, other_style])
    monkeypatch.setattr(harvest, "find_label", lambda name: (7, name))
    monkeypatch.setattr(
        harvest, "label_albums", lambda lid, stats: {common.norm_key("C", "Three"): ("C", "Three"), common.norm_key("D", "Four"): ("D", "Four")}
    )
    monkeypatch.setattr(harvest, "resolve_master", lambda a, t, s: dict(by_title[t], sources=[s]) if t in by_title else None)
    (tmp_path / "leads.json").write_text(json.dumps([lead("Ghost", "Ghost Album")]))
    monkeypatch.setattr(harvest, "_get", lambda *a, **k: pytest.fail("network"))

    harvest.main("jazz")

    saved = json.loads((tmp_path / "candidates.json").read_text())
    assert sorted(c["master_id"] for c in saved) == [1, 3]
    assert json.loads((tmp_path / "label_unresolved.json").read_text()) == []
    assert json.loads((tmp_path / "leads_unresolved.json").read_text()) == [{"artist": "Ghost", "title": "Ghost Album"}]


def test_harvest_main_without_leads_file_skips_leads(monkeypatch, tmp_path):
    site = fake_site(tmp_path, "missing.json")
    monkeypatch.setitem(SITES, "jazz", site)
    monkeypatch.setattr(common, "load_env", lambda: None)
    monkeypatch.setattr(harvest, "harvest_style", lambda style, stats: [])
    monkeypatch.setattr(harvest, "find_label", lambda name: None)

    harvest.main("jazz")

    assert json.loads((tmp_path / "candidates.json").read_text()) == []
    assert not (tmp_path / "leads_unresolved.json").exists()


def run_score(monkeypatch, tmp_path, candidates, site_id="jazz", fixed_cutoff=None, **kwargs):
    catalog = tmp_path / "albums.json"
    catalog.write_text(json.dumps([]))
    site = dataclasses.replace(SITES[site_id], cache=tmp_path, catalog=catalog, fixed_cutoff=fixed_cutoff)
    (tmp_path / "candidates.json").write_text(json.dumps(candidates))
    rated = []
    monkeypatch.setitem(SITES, site_id, site)
    monkeypatch.setattr(common, "load_env", lambda: None)
    monkeypatch.setattr(score, "calibrate", lambda catalog, fixed_cutoff=None: ([], fixed_cutoff or 6000))
    monkeypatch.setattr(score, "rate_entry", lambda entry, stats: rated.append(entry["master_id"]))
    score.main(site_id, **kwargs)
    return rated, json.loads((tmp_path / "scored.json").read_text())


def cand(master_id, want, have=1000, year=1970, styles=("Hard Bop",), evidence=None):
    e = make_entry(master_id, f"A{master_id}", f"T{master_id}", have=have, year=year, styles=styles)
    e["want"] = want
    if evidence:
        e["evidence"] = evidence
    return e


def test_score_rates_evidence_candidates_beyond_rankings(monkeypatch, tmp_path):
    ev = [{"source": "sideman", "url": "u", "note": ""}]
    candidates = [cand(1, 100), cand(2, 90), cand(3, 1, evidence=ev), cand(4, 1)]
    rated, saved = run_score(monkeypatch, tmp_path, candidates, rate=1, modern_from=2100)
    assert sorted(rated) == [1, 3]
    assert (tmp_path / "anchors.json").exists()
    assert saved["cutoff"] == 6000 and saved["band_size"] == 4


def test_score_funk_rating_set_ignores_evidence_free_candidates(monkeypatch, tmp_path):
    candidates = [cand(1, 100, styles=("Funk",)), cand(2, 1, styles=("Funk",)), cand(3, 1, year=2000, styles=("Boogie",))]
    rated, _ = run_score(monkeypatch, tmp_path, candidates, site_id="funk", rate=1)
    assert sorted(rated) == [1, 3]


def test_score_modern_uses_site_family(monkeypatch, tmp_path):
    candidates = [cand(1, 100), cand(2, 1, year=2000, styles=("Hard Bop",)), cand(3, 1, year=2000, styles=("Funk",))]
    rated, _ = run_score(monkeypatch, tmp_path, candidates, site_id="jazz", rate=1)
    assert sorted(rated) == [1, 2]


def canon(haves):
    return [{"id": f"a{i}", "artist": f"Artist {i}", "title": f"Title {i}"} for i in range(len(haves))]


def fake_resolve(haves):
    by_id = {f"Artist {i}": h for i, h in enumerate(haves)}
    return lambda album: {"id": album["id"], "master_id": 1, "matched": album["title"], "have": by_id[album["artist"]], "exact": True}


def test_calibrate_fixed_cutoff_ignores_canon_distribution(monkeypatch, capsys):
    haves = [100, 120, 200, 300, 5000, 7000, 8000, 9000, 9500, 9900]
    monkeypatch.setattr(score, "resolve_anchor", fake_resolve(haves))
    anchors, cutoff = score.calibrate(canon(haves), 1000)
    assert cutoff == 1000
    assert [a["have"] for a in anchors] == haves
    out = capsys.readouterr().out
    assert "fixed" in out and "anchors under cutoff 4 (40.0%)" in out


def test_calibrate_without_fixed_cutoff_lowers_to_canon_distribution(monkeypatch):
    haves = [100, 120, 200, 300, 5000, 7000, 8000, 9000, 9500, 9900]
    monkeypatch.setattr(score, "resolve_anchor", fake_resolve(haves))
    _, cutoff = score.calibrate(canon(haves))
    assert cutoff == 120


def test_calibrate_without_fixed_cutoff_keeps_start_cutoff_when_canon_is_popular(monkeypatch):
    haves = [7000, 8000, 9000, 9500, 9900]
    monkeypatch.setattr(score, "resolve_anchor", fake_resolve(haves))
    _, cutoff = score.calibrate(canon(haves))
    assert cutoff == score.START_CUTOFF


def test_score_main_passes_site_fixed_cutoff_to_band(monkeypatch, tmp_path):
    candidates = [cand(1, 10, have=499), cand(2, 10, have=500), cand(3, 10, have=999), cand(4, 10, have=1000)]
    rated, saved = run_score(monkeypatch, tmp_path, candidates, fixed_cutoff=1000, rate=10, modern_from=2100)
    assert sorted(rated) == [2, 3]
    assert saved["cutoff"] == 1000 and saved["band_size"] == 2
    assert json.loads((tmp_path / "anchors.json").read_text())["cutoff"] == 1000
