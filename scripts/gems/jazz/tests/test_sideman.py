from scripts.gems.jazz import sideman
from scripts.gems.jazz.sideman import leader_masters, performers, pick_players, record_release


def test_performers_keep_players_drop_staff_and_leader():
    release = {
        "extraartists": [
            {"id": 1, "name": "Curtis Fuller", "role": "Trombone"},
            {"id": 2, "name": "Rudy Van Gelder", "role": "Recorded By"},
            {"id": 3, "name": "John Coltrane", "role": "Tenor Saxophone"},
        ],
        "tracklist": [{"extraartists": [{"id": 4, "name": "Paul Chambers", "role": "Bass"}]}],
    }
    assert performers(release, "john coltrane") == [(1, "Curtis Fuller"), (4, "Paul Chambers")]


def test_performers_skip_missing_id():
    release = {"extraartists": [{"name": "X", "role": "Piano"}]}
    assert performers(release, "") == []


def test_pick_players_threshold_and_order():
    appearances = {
        1: {"name": "A", "owned": ["o1", "o2", "o3"]},
        2: {"name": "B", "owned": ["o1"]},
        3: {"name": "C", "owned": ["o1", "o2"]},
    }
    picked = pick_players(appearances, min_owned=2, limit=150)
    assert [p["id"] for p in picked] == [1, 3]


def test_leader_masters_keep_main_role_masters_only():
    page = {
        "releases": [
            {"id": 10, "type": "master", "role": "Main", "artist": "Curtis Fuller", "title": "Blues-ette"},
            {"id": 11, "type": "release", "role": "Main", "artist": "Curtis Fuller", "title": "x"},
            {"id": 12, "type": "master", "role": "Appearance", "artist": "Other", "title": "y"},
        ]
    }
    assert leader_masters(page) == [{"id": 10, "artist": "Curtis Fuller", "title": "Blues-ette"}]


def test_same_release_counted_once_per_performer():
    release = {"id": 99, "extraartists": [{"id": 1, "name": "Cannonball Adderley", "role": "Alto Saxophone"}]}
    appearances: dict[int, dict] = {}
    seen: set[int] = set()
    assert record_release(appearances, seen, release, "Miles Davis — Kind Of Blue", "miles davis")
    assert not record_release(appearances, seen, release, "Miles Davis — Kind Of Blue (Legacy Edition)", "miles davis")
    assert appearances[1]["owned"] == ["Miles Davis — Kind Of Blue"]
    assert appearances[1]["urls"] == ["https://www.discogs.com/release/99"]
    assert pick_players(appearances, min_owned=2, limit=150) == []


def test_distinct_releases_both_counted():
    appearances: dict[int, dict] = {}
    seen: set[int] = set()
    for rid in (1, 2):
        release = {"id": rid, "extraartists": [{"id": 7, "name": "Paul Chambers", "role": "Bass"}]}
        record_release(appearances, seen, release, f"L{rid}", "x")
    assert [p["id"] for p in pick_players(appearances, min_owned=2, limit=150)] == [7]


def test_owned_release_empty_normalized_title_returns_none_without_calling_discogs(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("_get must not be called")

    monkeypatch.setattr(sideman, "_get", fail)
    assert sideman._owned_release("Some Artist", "黒斑の侵蝕") is None
