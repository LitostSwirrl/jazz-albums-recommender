from scripts.gems.jazz.sideman import leader_masters, performers, pick_players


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
