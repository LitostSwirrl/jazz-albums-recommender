import html
import json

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
