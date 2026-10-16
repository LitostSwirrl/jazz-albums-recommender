import dataclasses

import pytest

from scripts.gems import shelves
from scripts.gems.sites import SITES
from scripts.recs import common


def pick(album_id):
    return {
        "id": album_id,
        "title": album_id.title(),
        "artist": "Artist",
        "year": 1970,
        "coverUrl": f"/covers/{album_id}.webp",
        "spotifyUrl": f"https://open.spotify.com/album/{album_id}",
        "tier": "pick",
    }


def shelf(shelf_id, items):
    return {
        "id": shelf_id,
        "title": shelf_id,
        "blurb": "",
        "type": "scene",
        "items": items,
    }


@pytest.fixture
def fake_site(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    out = tmp_path / "out"
    out.mkdir()
    site = dataclasses.replace(SITES["jazz"], catalog=data / "albums.json", out=out)
    monkeypatch.setitem(shelves.SITES, "jazz", site)
    ids = [f"a{n}" for n in range(8)]
    albums = [pick(i) for i in ids] + [{**pick("anchor1"), "tier": "anchor"}]
    common.save_json(site.catalog, albums)
    return site, ids


def test_min_items_is_five():
    assert shelves.MIN_ITEMS == 5


def test_short_shelf_is_dropped_and_listed(fake_site, capsys):
    site, ids = fake_site
    common.save_json(
        site.out / "shelves.json",
        [shelf("keep", ids[:5]), shelf("short", ids[5:8])],
    )
    shelves.main("jazz")
    recs = common.load_json(site.catalog.parent / "recommendations.json")
    assert [s["id"] for s in recs["shelves"]] == ["keep"]
    assert set(recs["albums"]) == set(ids[:5])
    manifest = common.load_json(site.catalog.parent / "recCoverManifest.json")
    assert set(manifest) == set(ids[:5])
    assert "dropped under 5 picks: short (3)" in capsys.readouterr().out


def test_non_pick_item_exits(fake_site):
    site, ids = fake_site
    common.save_json(site.out / "shelves.json", [shelf("bad", ids[:4] + ["anchor1"])])
    with pytest.raises(SystemExit, match="not picks"):
        shelves.main("jazz")


def test_writes_into_the_site_data_dir(fake_site):
    site, ids = fake_site
    common.save_json(site.out / "shelves.json", [shelf("keep", ids[:5])])
    shelves.main("jazz")
    assert (site.catalog.parent / "recommendations.json").exists()
    assert (site.catalog.parent / "recCoverManifest.json").exists()
