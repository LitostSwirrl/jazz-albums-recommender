import dataclasses
import json
from collections import Counter

import pytest
import requests

from scripts.gems import (
    anchor_notes,
    batches,
    connections,
    discogs_covers,
    discogs_tracks,
    harvest,
    quotes,
    score,
    spotify,
    usable,
)
from scripts.gems.sites import GEMS, SITES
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


def test_site_out_folders():
    assert SITES["funk"].out == GEMS / "out"
    assert SITES["jazz"].out == GEMS / "out" / "jazz"


def stage_site(monkeypatch, tmp_path):
    catalog = tmp_path / "data" / "albums.json"
    catalog.parent.mkdir()
    site = dataclasses.replace(
        SITES["jazz"], cache=tmp_path / "cache", out=tmp_path / "out", catalog=catalog
    )
    site.cache.mkdir()
    site.out.mkdir()
    monkeypatch.setitem(SITES, "jazz", site)
    monkeypatch.setattr(common, "load_env", lambda: None)
    monkeypatch.setattr(common, "cached_get_json", lambda *a, **k: pytest.fail("network"))
    monkeypatch.setattr(harvest, "_get", lambda *a, **k: pytest.fail("network"))
    monkeypatch.setattr(requests, "get", lambda *a, **k: pytest.fail("network"))
    return site


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))


def read(path):
    return json.loads(path.read_text())


def test_spotify_main_reads_and_writes_under_the_site(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    scored = [
        {"master_id": m, "artist": "Alpha", "title": f"Title {m}", "year": 1970, "passes_rating": True}
        for m in (1, 2)
    ]
    write(site.cache / "scored.json", {"candidates": scored})
    write(site.out / "round2.json", [{"master_id": 1}])
    write(site.out / "facts" / "1.json", {"original_year": 1969})
    searched = []

    def fake_search(query):
        searched.append(query)
        return [{"id": "sp1", "name": "Title 1", "artists": [{"name": "Alpha"}], "release_date": "1969-01-01", "album_type": "album"}]

    monkeypatch.setattr(spotify, "search", fake_search)
    spotify.main("jazz", "round2.json")

    saved = read(site.cache / "spotify.json")
    assert list(saved["matches"]) == ["1"]
    assert saved["matches"]["1"]["url"] == "https://open.spotify.com/album/sp1"
    assert saved["rejected"] == []
    assert all("Title 2" not in q for q in searched)


def test_spotify_main_without_list_checks_every_passing_candidate(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    scored = [
        {"master_id": 1, "artist": "Alpha", "title": "One", "year": 1970, "passes_rating": True},
        {"master_id": 2, "artist": "Beta", "title": "Two", "year": 1970, "passes_rating": False},
    ]
    write(site.cache / "scored.json", {"candidates": scored})
    monkeypatch.setattr(spotify, "search", lambda query: [])
    spotify.main("jazz")
    saved = read(site.cache / "spotify.json")
    assert saved["matches"] == {}
    assert [r["master_id"] for r in saved["rejected"]] == [1]


def test_batches_main_reads_and_writes_under_the_site(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    entries = [
        {
            "master_id": m, "artist": "A", "title": f"T{m}", "year": 1970, "labels": [], "styles": [],
            "main_release": m * 10, "have": 5, "rating": 4.5, "votes": 20, "country": "US",
        }
        for m in (1, 2, 3)
    ]
    write(site.out / "shortlist_topup.json", entries)
    write(site.out / "facts" / "2.json", {})
    batches.main("jazz", "shortlist_topup.json", 1)
    written = sorted(p.name for p in (site.out / "batches").glob("batch_*.json"))
    assert written == ["batch_01.json", "batch_02.json"]
    assert [b["master_id"] for b in read(site.out / "batches" / "batch_02.json")] == [3]


def test_quotes_main_reads_and_writes_under_the_site(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    write(
        site.out / "facts" / "7.json",
        {"master_id": 7, "facts": [{"source_url": "https://www.discogs.com/release/70", "quote": "x"}]},
    )
    write(site.out / "facts" / "7.check.json", {"facts": []})
    quotes.main("jazz")
    assert read(site.out / "quote_check.json") == {
        "7": [{"index": 0, "url": "https://www.discogs.com/release/70", "status": "discogs", "score": None}]
    }


def test_usable_reads_facts_and_quotes_from_the_site(monkeypatch, tmp_path, capsys):
    site = stage_site(monkeypatch, tmp_path)
    record = {
        "master_id": 7, "artist": "Alpha", "title": "One", "status": "ok",
        "facts": [{"claim": "kept", "source_url": "u1"}, {"claim": "dropped", "source_url": "u2"}],
    }
    write(site.out / "facts" / "7.json", record)
    write(
        site.out / "facts" / "7.check.json",
        {"verdict": "pass", "fields": {}, "facts": [{"index": 0, "result": "pass"}, {"index": 1, "result": "pass"}]},
    )
    quotes_seen = {"7": [{"index": 0, "status": "verbatim"}, {"index": 1, "status": "missing"}]}
    write(site.out / "quote_check.json", quotes_seen)

    _, _, keep = usable.usable("7", quotes_seen, "jazz")
    assert [f["claim"] for f in keep] == ["kept"]

    usable.main(["7"], "jazz")
    out = capsys.readouterr().out
    assert "## 7 Alpha - One [ok, pass]" in out and "kept" in out and "dropped" not in out


def test_usable_two_argument_call_still_means_funk(monkeypatch, tmp_path):
    funk = dataclasses.replace(SITES["funk"], out=tmp_path)
    monkeypatch.setitem(SITES, "funk", funk)
    write(tmp_path / "facts" / "9.json", {"facts": [{"claim": "c", "source_url": "u"}]})
    record, check, keep = usable.usable("9", {})
    assert record["facts"][0]["claim"] == "c" and check == {"facts": [], "fields": {}} and keep == []


def test_connections_main_reads_and_writes_under_the_site(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    write(site.cache / "anchors.json", {"anchors": [{"id": "anchor-1", "master_id": 100}, {"id": "no-master"}]})
    write(site.out / "round2.json", [{"master_id": 1}])
    write(site.out / "pool.json", [{"master_id": 2}, {"master_id": 3}])
    credits = {
        100: (1000, {5: {"name": "Sideman", "roles": {"Bass"}}}),
        2: (20, {5: {"name": "Sideman", "roles": {"Producer"}}}),
        3: (30, {6: {"name": "Other", "roles": {"Piano"}}}),
        1: (10, {}),
    }
    monkeypatch.setattr(connections, "people", lambda master_id: credits[master_id])

    connections.main("jazz", "pool.json")

    saved = read(site.out / "connections.json")
    assert list(saved) == ["2"]
    assert saved["2"][0]["anchor"] == "anchor-1" and saved["2"][0]["person"] == "Sideman"

    connections.main("jazz")
    assert read(site.out / "connections.json") == {}


def test_anchor_notes_main_reads_and_writes_under_the_site(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    write(site.catalog, [{"id": "anchor-1", "artist": "Leader", "title": "Anchor Album"}])
    write(site.out / "picks.json", [{"master_id": 2}, {"master_id": 3}])
    write(
        site.out / "connections.json",
        {
            "2": [
                {
                    "anchor": "anchor-1", "person": "Sideman", "pick_roles": ["Bass"], "anchor_roles": ["Piano"],
                    "pick_release": "https://www.discogs.com/release/20", "anchor_release": "https://www.discogs.com/release/10",
                }
            ]
        },
    )
    anchor_notes.main("jazz")
    saved = read(site.out / "anchor_notes.json")
    assert list(saved) == ["2"]
    assert saved["2"][0]["id"] == "anchor-1"
    assert "Sideman" in saved["2"][0]["note"] and "Anchor Album by Leader" in saved["2"][0]["note"]
    assert saved["2"][0]["sources"] == ["https://www.discogs.com/release/20", "https://www.discogs.com/release/10"]


def fake_discogs(monkeypatch, module):
    def fake_get(url, params=None):
        if "/masters/" in url:
            return {"main_release": 55, "images": [{"type": "primary", "uri": "https://img/x.jpg"}]}
        return {
            "released": "1970",
            "country": "US",
            "tracklist": [
                {"type_": "heading", "title": "Side A"},
                {"type_": "track", "title": "First"},
                {"type_": "track", "title": "Second"},
            ],
        }

    monkeypatch.setattr(module, "_get", fake_get)


def test_discogs_covers_main_reads_and_writes_the_site_catalog(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    fake_discogs(monkeypatch, discogs_covers)
    write(
        site.catalog,
        [
            {"id": "p1", "tier": "pick", "discogsMasterId": 5},
            {"id": "p2", "tier": "pick", "discogsMasterId": 6, "coverUrl": "keep"},
            {"id": "c1", "tier": "anchor"},
        ],
    )
    discogs_covers.main("jazz")
    albums = {a["id"]: a for a in read(site.catalog)}
    assert albums["p1"]["coverUrl"] == "https://img/x.jpg"
    assert albums["p2"]["coverUrl"] == "keep"
    assert "coverUrl" not in albums["c1"]


def test_discogs_tracks_main_reads_and_writes_beside_the_site_catalog(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    fake_discogs(monkeypatch, discogs_tracks)
    write(
        site.catalog,
        [{"id": "p1", "tier": "pick", "discogsMasterId": 5}, {"id": "p2", "tier": "pick", "discogsMasterId": 6}],
    )
    write(site.catalog.parent / "albumsDetail.json", {"p1": {"keyTracks": ["Only"]}, "p2": {"keyTracks": ["First", "Second"]}})
    discogs_tracks.main("jazz")
    detail = read(site.catalog.parent / "albumsDetail.json")
    assert detail["p1"]["keyTracks"] == ["First", "Second"]
    assert detail["p2"]["keyTracks"] == ["First", "Second"]


def anchor(artist="Leader", title="Anchor Album"):
    return {"artist": artist, "title": title}


def test_describe_unchanged_case_stays_plain():
    note = anchor_notes.describe("Sideman", "drums", anchor("Leader", "Anchor Album"), "drums")
    assert note == "Sideman plays drums here and plays drums on Anchor Album by Leader."


def test_describe_shared_lead_credit_is_not_called_leading():
    note = anchor_notes.describe("Jack DeJohnette", "drums", anchor("Keith Jarrett", "Standards Vol. 1"), "main artist")
    assert note == "Jack DeJohnette plays drums here and shares the lead credit on Standards Vol. 1 by Keith Jarrett."
    assert " leads Standards" not in note


def test_describe_own_record_still_reads_as_leading():
    note = anchor_notes.describe("Keith Jarrett", "drums", anchor("Keith Jarrett", "Standards Vol. 1"), "main artist")
    assert note == "Keith Jarrett plays drums here and leads Standards Vol. 1."


def test_describe_soloist_reads_as_a_soloist():
    note = anchor_notes.describe("Sideman", "soloist", anchor(), "soloist")
    assert note == "Sideman is a soloist here and is a soloist on Anchor Album by Leader."
    assert "plays soloist" not in note


def test_describe_title_ending_in_bang_or_question_gets_no_period():
    own = anchor_notes.describe("Jimmy Smith", "main artist", anchor("Jimmy Smith", "The Sermon!"), "main artist")
    assert own == "Also by Jimmy Smith: The Sermon!"
    led = anchor_notes.describe("Sideman", "bass", anchor("Sideman", "Who Is It?"), "main artist")
    assert led == "Sideman plays bass here and leads Who Is It?"
    other = anchor_notes.describe("Sideman", "bass", anchor("Leader", "Who Is It?"), "piano")
    assert other == "Sideman plays bass here and plays piano on Who Is It? by Leader."


def test_end_adds_a_period_only_when_missing():
    assert [anchor_notes.end(s) for s in ("a", "a.", "a!", "a?")] == ["a.", "a.", "a!", "a?"]


def master(title, *artists):
    return {"title": title, "artists": [{"name": a} for a in artists]}


def test_anchor_matches_canon_requires_title_and_artist():
    canon = {"artist": "Charles Mingus", "title": "Pithecanthropus Erectus"}
    assert connections.anchor_matches_canon(canon, master("Pithecanthropus Erectus", "Charles Mingus"))
    assert connections.anchor_matches_canon(canon, master("Pithecanthropus Erectus (Remastered)", "Charles Mingus (2)*"))
    assert not connections.anchor_matches_canon(canon, master("The Complete Atlantic Recordings", "Charles Mingus"))
    assert not connections.anchor_matches_canon(canon, master("Pithecanthropus Erectus", "Bill Evans"))
    assert connections.anchor_matches_canon(canon, master("Pithecanthropus Erectus", "Bill Evans", "Mingus"))


def test_anchor_matches_canon_rejects_empty_names():
    canon = {"artist": "Azimuth", "title": "Azimuth"}
    assert not connections.anchor_matches_canon(canon, master("", "Azymuth"))
    assert not connections.anchor_matches_canon(canon, master("Azimuth", "Azymuth"))
    assert connections.anchor_matches_canon(canon, master("Azimuth", "Azimuth (3)"))


def stage_verified(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    write(
        site.catalog,
        [
            {"id": "good", "artist": "Leader", "title": "Good Album"},
            {"id": "wrong", "artist": "Leader", "title": "Other Album"},
            {"id": "loose", "artist": "Leader", "title": "Loose Album"},
        ],
    )
    write(
        site.cache / "anchors.json",
        {
            "anchors": [
                {"id": "good", "master_id": 100, "exact": True},
                {"id": "wrong", "master_id": 101, "exact": True},
                {"id": "loose", "master_id": 102, "exact": False},
                {"id": "no-master"},
            ]
        },
    )
    write(site.out / "pool.json", [{"master_id": 2}])
    masters = {
        100: master("Good Album", "Leader"),
        101: master("Compilation", "Leader"),
        102: master("Loose Album", "Leader"),
    }
    credits = {
        100: (1000, {5: {"name": "Sideman", "roles": {"Bass"}}}),
        101: (1001, {5: {"name": "Sideman", "roles": {"Bass"}}}),
        102: (1002, {5: {"name": "Sideman", "roles": {"Bass"}}}),
        2: (20, {5: {"name": "Sideman", "roles": {"Producer"}}}),
    }
    monkeypatch.setattr(connections, "people", lambda master_id: credits[master_id])
    monkeypatch.setattr(connections, "cached_master", lambda master_id: masters[master_id])
    return site


def test_connections_without_the_flag_keeps_every_anchor(monkeypatch, tmp_path):
    site = stage_verified(monkeypatch, tmp_path)
    connections.main("jazz", "pool.json")
    assert {h["anchor"] for h in read(site.out / "connections.json")["2"]} == {"good", "wrong", "loose"}
    assert not (site.out / "anchors_dropped.json").exists()


def test_connections_verified_anchors_drops_unproven_matches_and_lists_them(monkeypatch, tmp_path, capsys):
    site = stage_verified(monkeypatch, tmp_path)
    connections.main("jazz", "pool.json", verified_anchors=True)
    assert {h["anchor"] for h in read(site.out / "connections.json")["2"]} == {"good"}
    dropped = {d["id"]: d for d in read(site.out / "anchors_dropped.json")}
    assert set(dropped) == {"wrong", "loose"}
    assert dropped["wrong"]["discogs_title"] == "Compilation" and dropped["wrong"]["canon_title"] == "Other Album"
    assert dropped["wrong"]["exact"] is True and dropped["loose"]["exact"] is False
    assert "Compilation" in capsys.readouterr().out


def test_cached_master_fails_loudly_instead_of_calling_discogs(monkeypatch, tmp_path):
    monkeypatch.setattr(common, "CACHE", tmp_path)
    monkeypatch.setattr(harvest, "_headers", lambda: {})
    monkeypatch.setattr(requests, "get", lambda *a, **k: pytest.fail("network"))
    with pytest.raises(LookupError):
        connections.cached_master(424242)


def test_role_ignores_non_musical_credits():
    for credit in ("A&R", "Cover", "Creative Director", "Reissue Producer", "Compiled By", "Liner Notes", "Cover [Illustration]"):
        assert anchor_notes.role([credit]) is None
    assert anchor_notes.role(["A&R", "Piano"]) == "piano"
    assert anchor_notes.role(["Producer", "Written-By"]) == "producer"


def test_describe_co_producer_and_producer_variants_read_as_producer():
    assert anchor_notes.describe("Pat", "co-producer", anchor(), "piano") == "Pat is credited here as producer and plays piano on Anchor Album by Leader."
    assert anchor_notes.describe("Pat", "piano", anchor(), "co-producer") == "Pat plays piano here and is credited as producer on Anchor Album by Leader."
    assert anchor_notes.describe("Pat", "producer", anchor(), "producer") == "Pat is credited as producer here and on Anchor Album by Leader."


def test_describe_voice_reads_as_singing():
    assert anchor_notes.describe("Pat", "voice", anchor(), "piano") == "Pat sings here and plays piano on Anchor Album by Leader."
    assert anchor_notes.describe("Pat", "piano", anchor(), "voice") == "Pat plays piano here and sings on Anchor Album by Leader."


def test_describe_performer_reads_as_performing():
    assert anchor_notes.describe("Pat", "performer", anchor(), "bass") == "Pat performs here and plays bass on Anchor Album by Leader."
    assert anchor_notes.describe("Pat", "bass", anchor(), "performer") == "Pat plays bass here and performs on Anchor Album by Leader."


def test_describe_leaders_own_group_is_the_own_record_branch():
    trio = anchor("McCoy Tyner", "Inception")
    assert anchor_notes.describe("McCoy Tyner Trio", "main artist", trio, "main artist") == "Also by McCoy Tyner: Inception."
    assert anchor_notes.describe("Tomasz Stańko Quartet", "main artist", anchor("Tomasz Stańko", "Soul of Things"), "main artist") == "Also by Tomasz Stańko: Soul of Things."
    assert anchor_notes.describe("Tomasz Stańko", "main artist", anchor("Tomasz Stańko Quartet", "Matka Joanna"), "main artist") == "Also by Tomasz Stańko Quartet: Matka Joanna."
    assert anchor_notes.describe("Jan Garbarek Group", "drums", anchor("Jan Garbarek", "Photo With Blue Sky"), "main artist") == "Jan Garbarek Group plays drums here and leads Photo With Blue Sky."


def test_describe_different_names_still_share_the_lead_credit():
    note = anchor_notes.describe("Max Roach", "main artist", anchor("Clifford Brown & Max Roach", "Study in Brown"), "main artist")
    assert note == "Max Roach leads this record and shares the lead credit on Study in Brown by Clifford Brown & Max Roach."
