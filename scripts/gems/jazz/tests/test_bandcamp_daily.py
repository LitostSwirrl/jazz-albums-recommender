import html
import json

import requests

from scripts.gems.jazz import bandcamp_daily
from scripts.gems.jazz.bandcamp_daily import albums_in_article, article_links


def _player(**kw):
    base = {
        "parent_tralbum_type": "a",
        "title": "Cut You Where You Was",
        "band_name": "Henry Threadgill",
        "tralbum_url": "https://henrythreadgill.bandcamp.com/album/cut-you-where-you-was",
        "tracklist": [{"artist": "Henry Threadgill", "track_title": "Fluoroscope"}],
    }
    return {**base, **kw}


def _article(players):
    return f'<div data-player-infos="{html.escape(json.dumps(players))}"></div>'


def test_article_links_dedupes_and_absolutizes():
    page = (
        '<a href="/best-jazz/the-best-jazz-on-bandcamp-august-2026">x</a>'
        '<a href="/best-jazz/the-best-jazz-on-bandcamp-august-2026">y</a>'
        '<a href="/best-jazz/some-other-feature">z</a>'
    )
    assert article_links(page) == [
        "https://daily.bandcamp.com/best-jazz/the-best-jazz-on-bandcamp-august-2026"
    ]


def test_album_uses_track_artist_over_band_name():
    page = _article([_player(band_name="Fresh Sound Records")])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]


def test_album_falls_back_to_band_name_without_tracklist():
    page = _article([_player(tracklist=[])])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]


def test_non_album_players_are_skipped():
    page = _article([_player(parent_tralbum_type="t")])
    assert albums_in_article(page) == []


def test_same_album_twice_in_article_counts_once():
    page = _article([_player()]) + _article([_player()])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]


BAD_URL = "https://daily.bandcamp.com/best-jazz/the-best-jazz-on-bandcamp-july-2026"
GOOD_URL = "https://daily.bandcamp.com/best-jazz/the-best-jazz-on-bandcamp-august-2026"


def _http_error(status):
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(response=response)


def _run_main(monkeypatch, tmp_path, fake_get):
    out = tmp_path / "leads_bandcamp.json"
    monkeypatch.setattr(bandcamp_daily, "_get", fake_get)
    monkeypatch.setattr(bandcamp_daily, "CACHE_DIR", tmp_path)
    monkeypatch.setitem(bandcamp_daily.LEAD_FILES, "bandcamp", out)
    bandcamp_daily.main()
    return json.loads(out.read_text(encoding="utf-8"))


def test_index_404_ends_pagination_and_malformed_article_is_skipped(
    monkeypatch, tmp_path, capsys
):
    index = (
        '<a href="/best-jazz/the-best-jazz-on-bandcamp-july-2026">a</a>'
        '<a href="/best-jazz/the-best-jazz-on-bandcamp-august-2026">b</a>'
    )
    pages = {
        BAD_URL: '<div data-player-infos="{not json"></div>',
        GOOD_URL: _article([_player()]),
    }

    def fake_get(url, params=None):
        if url == bandcamp_daily.INDEX:
            if params is None:
                return index
            raise _http_error(404)
        return pages[url]

    leads = _run_main(monkeypatch, tmp_path, fake_get)
    out = capsys.readouterr().out
    assert [(l["artist"], l["title"]) for l in leads] == [
        ("Henry Threadgill", "Cut You Where You Was")
    ]
    assert leads[0]["evidence"][0]["url"] == GOOD_URL
    assert f"skipped {BAD_URL}: JSONDecodeError" in out
    assert "1 skipped" in out
    assert "warning" not in out.lower()


def test_non_404_index_error_warns_with_page_number_and_keeps_collected_links(
    monkeypatch, tmp_path, capsys
):
    index = '<a href="/best-jazz/the-best-jazz-on-bandcamp-august-2026">b</a>'

    def fake_get(url, params=None):
        if url == bandcamp_daily.INDEX:
            if params is None:
                return index
            raise _http_error(500)
        return _article([_player()])

    leads = _run_main(monkeypatch, tmp_path, fake_get)
    out = capsys.readouterr().out
    assert len(leads) == 1
    assert "warning" in out.lower() and "page 2" in out


def test_warns_when_max_index_pages_reached(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(bandcamp_daily, "MAX_INDEX_PAGES", 2)
    counter = {"n": 0}

    def fake_get(url, params=None):
        if url == bandcamp_daily.INDEX:
            counter["n"] += 1
            return f'<a href="/best-jazz/the-best-jazz-on-bandcamp-may-{2000 + counter["n"]}">x</a>'
        return _article([_player()])

    _run_main(monkeypatch, tmp_path, fake_get)
    assert "warning" in capsys.readouterr().out.lower()


def test_none_tracklist_entries_are_skipped_when_picking_artist():
    page = _article([_player(band_name="Label", tracklist=[None, {"artist": "Henry Threadgill"}])])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]


def test_tracklist_of_only_none_falls_back_to_band_name():
    page = _article([_player(tracklist=[None])])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]


def test_unusable_tracklist_entry_does_not_lose_other_albums():
    other = _player(title="Other", band_name="Other Band", tracklist=[None])
    page = _article([_player(tracklist=[None, 5]), other])
    assert albums_in_article(page) == [
        ("Henry Threadgill", "Cut You Where You Was"),
        ("Other Band", "Other"),
    ]


def test_none_player_entry_is_skipped_without_losing_the_rest():
    page = _article([None, _player()])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]
