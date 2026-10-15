import dataclasses
import json

import pytest

from scripts.gems.jazz import write_pack
from scripts.gems.sites import SITES
from scripts.recs import common

ERAS = [
    {"id": "swing", "years": [1930, 1945]},
    {"id": "hard-bop", "years": [1953, 1965]},
    {"id": "fusion", "years": [1969, 1980]},
    {"id": "contemporary", "years": [1980, 2025]},
]
URL = "https://open.spotify.com/album/" + "a" * 22


def canon_album(i, **extra):
    return {
        "id": f"canon-{i}", "title": f"Canon {i}", "artist": "Old Master", "artistId": "old-master",
        "year": 1960, "label": "Blue Note", "era": "hard-bop", "genres": ["bop"],
        "albumDNA": "text", "coverUrl": f"/covers/{i}.webp", "spotifyUrl": URL, **extra,
    }


def stage(monkeypatch, tmp_path, canon=None, detail=None):
    data = tmp_path / "data"
    data.mkdir()
    out = tmp_path / "out"
    out.mkdir()
    cache = tmp_path / "cache"
    cache.mkdir()
    site = dataclasses.replace(SITES["jazz"], cache=cache, out=out, catalog=data / "albums.json")
    monkeypatch.setitem(SITES, "jazz", site)
    canon = [canon_album(1), canon_album(2)] if canon is None else canon
    dump(data / "albums.json", canon)
    dump(data / "albumsDetail.json", {a["id"]: {"keyTracks": [a["id"]]} for a in canon} if detail is None else detail)
    dump(data / "eras.json", ERAS)
    dump(cache / "spotify.json", {"matches": {}})
    dump(out / "picks.json", [])
    dump(out / "dna.json", {})
    return site


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def load(path):
    return json.loads(path.read_text())


def pick_entry(mid, artist="New Artist", title="New Album", year=1970, styles=("Hard Bop",), **extra):
    return {
        "master_id": mid, "artist": artist, "title": title, "year": year, "styles": list(styles),
        "labels": ["Some Label"], "spotify_url": URL, "origin_country": "US", "original_year": year,
        "original_label": None, "usable_facts": 3, **extra,
    }


def add(site, *picks, dna=None, notes=None, fixes=None, matches=None):
    dump(site.out / "picks.json", list(picks))
    dump(site.out / "dna.json", {str(p["master_id"]): {"text": f"dna {p['master_id']}", "facts": [0]} for p in picks} if dna is None else dna)
    if notes is not None:
        dump(site.out / "anchor_notes.json", notes)
    if fixes is not None:
        dump(site.out / "field_resolutions.json", fixes)
    if matches is not None:
        dump(site.cache / "spotify.json", {"matches": matches})


def albums_of(site):
    return load(site.catalog)


def test_zero_picks_only_adds_anchor_tier_and_detail_is_unchanged(monkeypatch, tmp_path, capsys):
    site = stage(monkeypatch, tmp_path)
    before = load(site.catalog)
    detail_bytes = (site.catalog.parent / "albumsDetail.json").read_text()
    write_pack.main()
    after = albums_of(site)
    assert [{k: v for k, v in a.items() if k != "tier"} for a in after] == before
    assert all(a["tier"] == "anchor" for a in after)
    assert (site.catalog.parent / "albumsDetail.json").read_text() == detail_bytes
    assert site.catalog.read_text() == json.dumps(after, ensure_ascii=False, indent=2) + "\n"
    assert "anchors 2" in capsys.readouterr().out


def test_rerun_is_idempotent(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(1), pick_entry(2, title="Other"), notes={"1": [{"id": "canon-1", "note": "n", "sources": ["u"]}]})
    write_pack.main()
    first = (site.catalog.read_text(), (site.catalog.parent / "albumsDetail.json").read_text())
    write_pack.main()
    assert (site.catalog.read_text(), (site.catalog.parent / "albumsDetail.json").read_text()) == first
    assert len(albums_of(site)) == 4


def test_pick_fields_and_key_order(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(7, artist="Alpha (2)", title="Beta*", year=1971, styles=("Fusion", "Jazz-Rock"), original_label="Orig"))
    write_pack.main()
    pick = albums_of(site)[-1]
    assert list(pick) == [
        "id", "title", "artist", "artistId", "year", "label", "era", "genres", "albumDNA",
        "spotifyUrl", "tier", "country", "region", "discogsMasterId",
    ]
    assert pick["id"] == "beta-alpha" and pick["artistId"] == "alpha" and pick["title"] == "Beta" and pick["artist"] == "Alpha"
    assert pick["year"] == 1971 and pick["label"] == "Orig" and pick["era"] == "fusion"
    assert pick["genres"] == ["fusion", "jazz-rock"] and pick["albumDNA"] == "dna 7"
    assert pick["spotifyUrl"] == URL and pick["tier"] == "pick" and pick["discogsMasterId"] == 7
    assert load(site.catalog.parent / "albumsDetail.json")["beta-alpha"] == {}


def test_label_falls_back_to_first_label(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(1))
    write_pack.main()
    assert albums_of(site)[-1]["label"] == "Some Label"


def test_resolutions_override_pick_fields(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(
        site, pick_entry(1, origin_country="UK"),
        fixes={"1": {"original_year": 1955, "original_label": "Fixed", "origin_country": "Japan", "display_artist": "Fixed Artist", "discogs_master_id": 99, "basis": "why"}},
    )
    write_pack.main()
    pick = albums_of(site)[-1]
    assert pick["year"] == 1955 and pick["label"] == "Fixed" and pick["era"] == "hard-bop"
    assert pick["artist"] == "Fixed Artist" and pick["artistId"] == "fixed-artist"
    assert pick["discogsMasterId"] == 99 and pick["country"] == "Japan" and pick["region"] == "Asia & Middle East"
    assert "basis" not in pick


def test_country_and_region_mapping(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(1, title="A", origin_country="US"), pick_entry(2, title="B", origin_country="Japan"), pick_entry(3, title="C", origin_country="Atlantis"))
    write_pack.main()
    one, two, three = albums_of(site)[-3:]
    assert (one["country"], one["region"]) == ("United States", "North America")
    assert (two["country"], two["region"]) == ("Japan", "Asia & Middle East")
    assert (three["country"], three["region"]) == ("Atlantis", "Other")


def test_iso_codes_become_country_names(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(
        site,
        pick_entry(1, title="A", origin_country="DE"),
        pick_entry(2, title="B", origin_country="JP"),
        pick_entry(3, title="C", origin_country="BR"),
        pick_entry(4, title="D", origin_country="US"),
    )
    write_pack.main()
    got = [(a["country"], a["region"]) for a in albums_of(site)[-4:]]
    assert got == [
        ("Germany", "Europe"),
        ("Japan", "Asia & Middle East"),
        ("Brazil", "Latin America & Caribbean"),
        ("United States", "North America"),
    ]


def test_country_and_region_of_helper_covers_every_code():
    codes = "GB DE JP BR NO SE DK FR IT PL AR FI NL IL TN AT PK CH AM".split()
    for code in codes:
        country, _ = write_pack.country_and_region(code)
        assert len(country) > 2 and country != code
    assert write_pack.country_and_region("GB")[0] == "United Kingdom"
    assert write_pack.country_and_region("Australia")[0] == "Australia"


def test_era_comes_from_assign_era(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(1, title="A", year=1940, styles=("Big Band",)), pick_entry(2, title="B", year=1990, styles=("Hard Bop",)))
    write_pack.main()
    one, two = albums_of(site)[-2:]
    assert one["era"] == "swing" and two["era"] == "contemporary"


def test_id_collision_gets_numeric_suffix(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path, canon=[canon_album(1, id="album-x-y")])
    add(site, pick_entry(1, artist="Y", title="Album X"), pick_entry(2, artist="Y", title="Album X"), pick_entry(3, artist="Y", title="Album X"))
    write_pack.main()
    assert [a["id"] for a in albums_of(site)] == ["album-x-y", "album-x-y-2", "album-x-y-3", "album-x-y-4"]


def test_non_latin_names_fall_back_to_spotify(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(1, artist="日本人", title="日本語"), matches={"1": {"url": URL, "name": "Nihongo", "artists": "Real Name, Guest"}})
    write_pack.main()
    pick = albums_of(site)[-1]
    assert pick["artist"] == "Real Name" and pick["title"] == "Nihongo" and pick["id"] == "nihongo-real-name"


def test_empty_slug_falls_back_to_master_id(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(12, artist="日本人", title="日本語"), matches={"12": {"url": URL, "name": "日本語", "artists": "日本人"}})
    write_pack.main()
    pick = albums_of(site)[-1]
    assert pick["id"] == "album-12" and pick["artistId"] == "artist-12"


def test_returning_pick_keeps_cover_and_detail(monkeypatch, tmp_path):
    old = {**canon_album(9, id="old-id", discogsMasterId=5, tier="pick")}
    site = stage(monkeypatch, tmp_path, canon=[canon_album(1, tier="anchor"), old], detail={"canon-1": {"k": 1}, "old-id": {"keyTracks": ["a", "b"]}})
    add(site, pick_entry(5, title="Renamed"))
    write_pack.main()
    albums = albums_of(site)
    pick = albums[-1]
    assert pick["coverUrl"] == "/covers/9.webp"
    assert list(pick).index("coverUrl") == list(pick).index("albumDNA") + 1
    assert [a["id"] for a in albums] == ["canon-1", "renamed-new-artist"]
    detail = load(site.catalog.parent / "albumsDetail.json")
    assert detail == {"canon-1": {"k": 1}, "renamed-new-artist": {"keyTracks": ["a", "b"]}}


def test_removed_pick_loses_its_detail_and_canon_detail_survives(monkeypatch, tmp_path):
    old = canon_album(9, id="gone", discogsMasterId=5, tier="pick")
    site = stage(monkeypatch, tmp_path, canon=[canon_album(1), old], detail={"canon-1": {"k": 1}, "gone": {"x": 1}})
    write_pack.main()
    assert load(site.catalog.parent / "albumsDetail.json") == {"canon-1": {"k": 1}}
    assert [a["id"] for a in albums_of(site)] == ["canon-1"]


def test_anchors_present_only_when_notes_exist(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(
        site, pick_entry(1, title="With"), pick_entry(2, title="Without"),
        notes={"1": [{"id": "canon-2", "note": "shared bassist", "sources": ["u"]}], "2": []},
    )
    write_pack.main()
    with_, without = albums_of(site)[-2:]
    assert with_["anchors"] == [{"id": "canon-2", "note": "shared bassist"}]
    assert list(with_)[-2:] == ["anchors", "discogsMasterId"]
    assert "anchors" not in without


def test_anchor_to_a_non_anchor_id_raises_and_writes_nothing(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    before = site.catalog.read_text()
    add(
        site, pick_entry(1),
        notes={"1": [{"id": "canon-1", "note": "n", "sources": []}, {"id": "nope", "note": "n", "sources": []}, {"id": "new-album-new-artist", "note": "n", "sources": []}]},
    )
    with pytest.raises(ValueError) as err:
        write_pack.main()
    assert "nope" in str(err.value) and "new-album-new-artist" in str(err.value) and "canon-1" not in str(err.value)
    assert site.catalog.read_text() == before


def test_pick_without_text_is_skipped_and_listed(monkeypatch, tmp_path, capsys):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(1, title="Has"), pick_entry(2, title="Lacks"), dna={"1": {"text": "dna 1", "facts": [0]}})
    write_pack.main()
    assert [a["title"] for a in albums_of(site)[-1:]] == ["Has"]
    out = capsys.readouterr().out
    assert "picks 1" in out and "skipped (no text) ['2']" in out and "with anchors 0" in out
    assert "'hard-bop': 1" in out


def test_missing_anchor_notes_and_resolutions_files_mean_none(monkeypatch, tmp_path):
    site = stage(monkeypatch, tmp_path)
    add(site, pick_entry(1))
    assert not (site.out / "anchor_notes.json").exists() and not (site.out / "field_resolutions.json").exists()
    write_pack.main()
    assert albums_of(site)[-1]["tier"] == "pick"


def test_round_trip_format_matches_the_real_pack():
    for name in ("albums.json", "albumsDetail.json"):
        text = (common.ROOT / "src" / "sites" / "jazz" / "data" / name).read_text()
        assert json.dumps(json.loads(text), ensure_ascii=False, indent=2) + "\n" == text
