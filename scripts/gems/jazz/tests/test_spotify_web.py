import pytest

from scripts.gems import spotify_merge, spotify_web
from scripts.gems.jazz.tests.test_sites import read, stage_site, write

ID_A = "4OfFoA0vhXEWLdL8Uu06P4"
ID_B = "4TbPcaReoR0S2CwYSpivfX"


def card(album_id, text):
    return {"href": f"/album/{album_id}", "text": text}


def test_card_lines_split_and_drop_blanks():
    assert spotify_web.card_lines("Slick!\n\n 2018 • Grant Green \n") == ["Slick!", "2018 • Grant Green"]


def test_parse_cards_keeps_album_cards_in_page_order():
    raw = [
        card(ID_A, "Majko Zemljo\n\n1974 • Asanović Tihomir Pop"),
        {"href": "/artist/0abc", "text": "Someone\n\nArtist"},
        {"href": "", "text": "No link\n\n2000 • X"},
        card("short", "Bad id\n\n2000 • X"),
        card(ID_B, ""),
        card(ID_B, "Majko Zemljo / Pop (2018 Remaster)\n\n2018 • Asanović Tihomir Pop"),
    ]
    assert spotify_web.parse_cards(raw) == [
        {"href": f"/album/{ID_A}", "lines": ["Majko Zemljo", "1974 • Asanović Tihomir Pop"]},
        {"href": f"/album/{ID_B}", "lines": ["Majko Zemljo / Pop (2018 Remaster)", "2018 • Asanović Tihomir Pop"]},
    ]


def test_parse_cards_caps_at_twenty():
    raw = [card(ID_A, f"Album {i}\n\n2000 • X") for i in range(30)]
    parsed = spotify_web.parse_cards(raw)
    assert len(parsed) == 20 and parsed[-1]["lines"][0] == "Album 19"


def test_parsed_cards_feed_the_merge_item_reader():
    items = spotify_merge.web_items(
        spotify_web.parse_cards([card(ID_A, "Majko Zemljo\n\n1974 • Asanović Tihomir Pop, Guest")])
    )
    assert items == [
        {
            "id": ID_A,
            "name": "Majko Zemljo",
            "artists": [{"name": "Asanović Tihomir Pop"}, {"name": "Guest"}],
            "release_date": "1974",
        }
    ]


def test_first_pass_query_uses_first_artist_and_cleaned_title():
    c = {"artist": "Grant Green (2)", "title": "Slick! (Live) - Oil Can Harry’s"}
    assert spotify_web.search_query(c) == "Grant Green Slick! - Oil Can Harry’s"
    assert spotify_web.search_query({"artist": "Quincy Jones & Ray Charles", "title": "Duo"}) == "Quincy Jones Duo"
    assert spotify_web.search_query({"artist": "Tony Allen / Adrian Younge", "title": "Jazz Is Dead 18"}) == "Tony Allen Jazz Is Dead 18"
    assert spotify_web.search_query({"artist": "Milt Jackson With Wes Montgomery", "title": "Bags"}) == "Milt Jackson Bags"


def test_second_pass_query_is_title_then_distinctive_artist_word():
    c = {"artist": "The Quantic Soul Orchestra", "title": "Tropidélico (Deluxe)"}
    assert spotify_web.search_query(c, second=True) == "Tropidélico quantic"


def test_search_url_percent_encodes_the_query():
    assert (
        spotify_web.search_url("Grant Green Slick! - Live at Oil Can Harry’s")
        == "https://open.spotify.com/search/Grant%20Green%20Slick%21%20-%20Live%20at%20Oil%20Can%20Harry%E2%80%99s/albums"
    )
    assert spotify_web.search_url("Ragnarök A/B") == "https://open.spotify.com/search/Ragnar%C3%B6k%20A%2FB/albums"


def albums(*ids):
    return [{"master_id": m, "artist": f"Artist {m}", "title": f"Title {m}"} for m in ids]


def test_collect_records_cards_and_empty_pages_and_skips_recorded_albums(tmp_path):
    path = tmp_path / "spotify_web.json"
    write(path, {"1": {"url": "u1", "results": [{"href": "/album/x", "lines": ["old"]}]}})
    calls = []
    pages = {
        spotify_web.search_url("Artist 2 Title 2"): [card(ID_A, "Title 2\n\n1970 • Artist 2")],
        spotify_web.search_url("Artist 3 Title 3"): [],
    }
    stats = spotify_web.collect(albums(1, 2, 3), path, lambda url: (calls.append(url), pages[url])[1], pace=0)
    saved = read(path)
    assert sorted(saved) == ["1", "2", "3"]
    assert saved["1"]["url"] == "u1"
    assert saved["2"] == {
        "url": spotify_web.search_url("Artist 2 Title 2"),
        "results": [{"href": f"/album/{ID_A}", "lines": ["Title 2", "1970 • Artist 2"]}],
    }
    assert saved["3"]["results"] == []
    assert len(calls) == 2
    assert dict(stats) == {"done": 2, "with_cards": 1, "empty": 1}


def test_collect_retries_a_failed_page_once_then_counts_an_error_without_recording(tmp_path):
    path = tmp_path / "spotify_web.json"
    attempts = []

    def fetch(url):
        attempts.append(url)
        if "Title%201" in url:
            raise spotify_web.PageError("timeout")
        if "Title%202" in url and attempts.count(url) == 1:
            raise spotify_web.PageError("flaky")
        return [card(ID_A, "T\n\n1970 • A")]

    stats = spotify_web.collect(albums(1, 2), path, fetch, pace=0)
    assert sorted(read(path)) == ["2"]
    assert len(attempts) == 4
    assert dict(stats) == {"errors": 1, "done": 1, "with_cards": 1}

    again = []
    spotify_web.collect(albums(1, 2), path, lambda url: (again.append(url), [])[1], pace=0)
    assert len(again) == 1 and sorted(read(path)) == ["1", "2"]


def test_collect_keeps_progress_when_a_later_album_crashes(tmp_path):
    path = tmp_path / "spotify_web.json"

    def fetch(url):
        if "Title%202" in url:
            raise KeyboardInterrupt
        return []

    with pytest.raises(KeyboardInterrupt):
        spotify_web.collect(albums(1, 2), path, fetch, pace=0)
    assert sorted(read(path)) == ["1"]


def test_collect_limit_counts_new_albums_only(tmp_path):
    path = tmp_path / "spotify_web.json"
    write(path, {"1": {"url": "u", "results": []}})
    calls = []
    stats = spotify_web.collect(albums(1, 2, 3, 4), path, lambda url: (calls.append(url), [])[1], limit=2, pace=0)
    assert sorted(read(path)) == ["1", "2", "3"] and stats["done"] == 2


def test_collect_waits_between_page_loads(monkeypatch, tmp_path):
    clock = {"now": 100.0}
    sleeps = []
    monkeypatch.setattr(spotify_web.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(spotify_web.time, "sleep", lambda s: (sleeps.append(s), clock.update(now=clock["now"] + s)))
    spotify_web.collect(albums(1, 2, 3), tmp_path / "w.json", lambda url: [], pace=3.0)
    assert sleeps[0] == 0.0 and sleeps[1:] == [3.0, 3.0]


def test_albums_to_collect_second_pass_takes_rejected_and_unresolved(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    write(site.out / "spotify_list.json", albums(1, 2, 3, 4))
    write(
        site.cache / "spotify.json",
        {"matches": {"1": {}}, "rejected": [{"master_id": 2}], "unresolved": ["3"]},
    )
    assert [c["master_id"] for c in spotify_web.albums_to_collect(site, "spotify_list.json", False)] == [1, 2, 3, 4]
    assert [c["master_id"] for c in spotify_web.albums_to_collect(site, "spotify_list.json", True)] == [2, 3]


def merge_inputs(site, with_web):
    scored = [
        {"master_id": 1, "artist": "Alpha", "title": "One", "year": 1970, "passes_rating": True},
        {"master_id": 2, "artist": "Beta", "title": "Two", "year": 1970, "passes_rating": True},
    ]
    write(site.cache / "scored.json", {"candidates": scored})
    write(site.out / "spotify_list.json", [{"master_id": 1, "artist": "Alpha", "title": "One"}, {"master_id": 2, "artist": "Beta", "title": "Two"}])
    for m in (1, 2):
        write(site.out / "facts" / f"{m}.json", {})
    if with_web:
        write(
            site.out / "spotify_web.json",
            {"1": {"url": "u", "results": [{"href": f"/album/{ID_A}", "lines": ["One", "1970 • Alpha"]}]}},
        )


def test_merge_main_reads_web_cards_under_the_site_without_optional_files(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    merge_inputs(site, with_web=True)
    spotify_merge.main("jazz", "spotify_list.json")
    saved = read(site.cache / "spotify.json")
    assert list(saved["matches"]) == ["1"]
    assert saved["matches"]["1"]["url"] == f"https://open.spotify.com/album/{ID_A}"
    assert saved["matches"]["1"]["source"] == "web"
    assert saved["unresolved"] == ["2"] and saved["rejected"] == []


def test_merge_main_with_no_web_files_leaves_everything_unresolved(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    merge_inputs(site, with_web=False)
    spotify_merge.main("jazz", "spotify_list.json")
    saved = read(site.cache / "spotify.json")
    assert saved["matches"] == {} and saved["unresolved"] == ["1", "2"]


def test_merge_main_applies_manual_and_second_pass_files_from_the_site(monkeypatch, tmp_path):
    site = stage_site(monkeypatch, tmp_path)
    merge_inputs(site, with_web=False)
    write(site.out / "spotify_web2.json", {"1": {"url": "u2", "results": [{"href": f"/album/{ID_A}", "lines": ["One", "1970 • Alpha"]}]}})
    write(
        site.out / "spotify_manual.json",
        {"2": {"url": f"https://open.spotify.com/album/{ID_B}", "name": "Two", "artists": "Beta", "release_date": "1970", "basis": "checked"}},
    )
    spotify_merge.main("jazz", "spotify_list.json")
    saved = read(site.cache / "spotify.json")
    assert saved["matches"]["1"]["source"] == "web"
    assert saved["matches"]["2"]["source"] == "manual" and saved["matches"]["2"]["basis"] == "checked"
    assert saved["unresolved"] == [] and saved["rejected"] == []
