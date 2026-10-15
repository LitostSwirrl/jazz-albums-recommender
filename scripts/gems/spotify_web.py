"""Gems stage 3a: collect open.spotify.com album-search result cards.

Runs a logged-out Playwright browser over the albums in a list, one search
page each, and records the raw result cards (album link plus the card's text
lines) for spotify_merge to match. No Spotify credentials, no API calls.
The first pass searches "<first artist> <title>"; --second searches
"<title> <distinctive artist word>" for albums the merge left rejected or
unresolved. Saves after every album and skips albums already recorded.

Consumes the site's out/<list> and, for --second, cache/spotify.json.
Produces the site's out/spotify_web.json (out/spotify_web2.json with --second).
Run: python3 -m scripts.gems.spotify_web --site jazz --list spotify_list.json [--second] [--limit N]
"""

import argparse
import re
import time
import urllib.parse
from collections import Counter

from scripts.gems import spotify as sp
from scripts.gems.sites import SITES
from scripts.recs import common

MAX_CARDS = 20
PACE = 3.0
LOAD_TIMEOUT_MS = 20000
SETTLE_MS = 1000
CARD_SELECTOR = '[data-testid^="search-category-card-"]'
NO_RESULTS_TEXT = "No results found"
ALBUM_HREF = re.compile(r"^/album/[A-Za-z0-9]{22}$")
READY_JS = (
    f"() => document.querySelector('{CARD_SELECTOR}') !== null"
    f" || document.body.innerText.includes('{NO_RESULTS_TEXT}')"
)
CARDS_JS = (
    f"() => [...document.querySelectorAll('{CARD_SELECTOR}')].map(card => ({{"
    "href: card.querySelector('a[href^=\"/album/\"]')?.getAttribute('href') ?? '',"
    "text: card.innerText}))"
)


class PageError(Exception):
    pass


def first_artist(artist: str) -> str:
    return re.split(r"\s+(?:/|&|And|With|Feat\.?)\s+", artist)[0]


def search_query(candidate: dict, second: bool = False) -> str:
    artist = sp.clean_artist(candidate["artist"])
    title = sp.clean_title(candidate["title"])
    if second:
        return f"{title} {sp.distinctive_word(artist)}"
    return f"{first_artist(artist)} {title}"


def search_url(query: str) -> str:
    return (
        f"https://open.spotify.com/search/{urllib.parse.quote(query, safe='')}/albums"
    )


def card_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_cards(raw: list[dict]) -> list[dict]:
    results = []
    for card in raw:
        lines = card_lines(card["text"])
        if ALBUM_HREF.match(card["href"]) and lines:
            results.append({"href": card["href"], "lines": lines})
    return results[:MAX_CARDS]


def albums_to_collect(site, list_name: str, second: bool) -> list[dict]:
    albums = common.load_json(site.out / list_name)
    if not second:
        return albums
    merged = common.load_json(site.cache / "spotify.json")
    wanted = {str(r["master_id"]) for r in merged["rejected"]} | {
        str(m) for m in merged["unresolved"]
    }
    return [c for c in albums if str(c["master_id"]) in wanted]


def collect(
    candidates: list[dict],
    path,
    fetch,
    second: bool = False,
    limit: int | None = None,
    pace: float = PACE,
) -> Counter:
    done = common.load_json(path) if path.exists() else {}
    todo = [c for c in candidates if str(c["master_id"]) not in done]
    if limit is not None:
        todo = todo[:limit]
    stats: Counter = Counter()
    last_load = float("-inf")

    def load(url: str) -> list[dict] | None:
        nonlocal last_load
        for _ in range(2):
            time.sleep(max(0.0, last_load + pace - time.monotonic()))
            last_load = time.monotonic()
            try:
                return parse_cards(fetch(url))
            except PageError:
                continue
        return None

    for i, c in enumerate(todo, 1):
        url = search_url(search_query(c, second))
        results = load(url)
        if results is None:
            stats["errors"] += 1
        else:
            done[str(c["master_id"])] = {"url": url, "results": results}
            common.save_json(path, done)
            stats["done"] += 1
            stats["with_cards" if results else "empty"] += 1
        if i % 25 == 0:
            print(f"  {i}/{len(todo)}: {dict(stats)}")
    return stats


def browser_fetch(page):
    def fetch(url: str) -> list[dict]:
        try:
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function(READY_JS, timeout=LOAD_TIMEOUT_MS)
            page.wait_for_timeout(SETTLE_MS)
            return page.evaluate(CARDS_JS)
        except Exception as exc:
            raise PageError(str(exc)) from exc

    return fetch


def main(
    site_id: str,
    list_name: str,
    second: bool = False,
    limit: int | None = None,
) -> None:
    from playwright.sync_api import sync_playwright

    site = SITES[site_id]
    candidates = albums_to_collect(site, list_name, second)
    path = site.out / ("spotify_web2.json" if second else "spotify_web.json")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="en-US")
        try:
            stats = collect(candidates, path, browser_fetch(page), second, limit)
        finally:
            browser.close()
    print(
        f"{len(candidates)} albums in scope: {stats['done']} done "
        f"({stats['with_cards']} with cards, {stats['empty']} empty), {stats['errors']} errors"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    parser.add_argument("--list", required=True, help="file under the site's out/")
    parser.add_argument(
        "--second",
        action="store_true",
        help="reworded queries for albums the merge left rejected or unresolved",
    )
    parser.add_argument("--limit", type=int, help="stop after this many new albums")
    args = parser.parse_args()
    main(args.site, args.list, args.second, args.limit)
