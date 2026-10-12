import html
import json
import re

import requests

from scripts.gems.jazz.leads import CACHE_DIR, LEAD_FILES, lead
from scripts.recs import common

BASE = "https://daily.bandcamp.com"
INDEX = f"{BASE}/best-jazz"
ARTICLE_RE = re.compile(r'href="(/best-jazz/the-best-jazz-on-bandcamp-[a-z]+-\d{4})"')
PLAYER_RE = re.compile(r'data-player-infos="([^"]*)"')
HEADERS = {"User-Agent": "SmackCatsGems/1.0"}
MAX_INDEX_PAGES = 40


def _get(url: str, params: dict | None = None) -> str:
    return common.cached_get_json(
        "bandcamp_daily", url, params=params, headers=HEADERS, min_interval=2.0, as_text=True
    )


def article_links(index_html: str) -> list[str]:
    return sorted({BASE + path for path in ARTICLE_RE.findall(index_html)})


def albums_in_article(article_html: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for raw in PLAYER_RE.findall(article_html):
        for player in json.loads(html.unescape(raw)):
            if not isinstance(player, dict) or player.get("parent_tralbum_type") != "a":
                continue
            tracks = player.get("tracklist") or []
            artist = next(
                (t["artist"] for t in tracks if isinstance(t, dict) and t.get("artist")),
                player.get("band_name") or "",
            )
            title = player.get("title") or ""
            pair = (artist.strip(), title.strip())
            if pair[0] and pair[1] and pair not in found:
                found.append(pair)
    return found


def main() -> None:
    links: list[str] = []
    ended = False
    for page in range(1, MAX_INDEX_PAGES + 1):
        params = None if page == 1 else {"page": page}
        try:
            index_html = _get(INDEX, params)
        except requests.RequestException as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status != 404:
                print(f"  warning: index page {page} failed ({type(exc).__name__}), stopping pagination")
            ended = True
            break
        new = [u for u in article_links(index_html) if u not in links]
        if not new:
            ended = True
            break
        links.extend(new)
    if not ended:
        print(f"  warning: reached MAX_INDEX_PAGES={MAX_INDEX_PAGES} without the index ending")
    print(f"{len(links)} column articles")
    by_year: dict[str, int] = {}
    leads: list[dict] = []
    skipped = 0
    for url in links:
        try:
            albums = albums_in_article(_get(url))
        except (requests.RequestException, ValueError, TypeError, AttributeError) as exc:
            print(f"  skipped {url}: {type(exc).__name__}")
            skipped += 1
            continue
        year = url.rsplit("-", 1)[-1]
        by_year[year] = by_year.get(year, 0) + len(albums)
        leads.extend(lead(a, t, "bandcamp_daily", url) for a, t in albums)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    common.save_json(LEAD_FILES["bandcamp"], leads)
    print(
        f"{len(leads)} album leads by column year {dict(sorted(by_year.items()))}; "
        f"{skipped} skipped"
    )


if __name__ == "__main__":
    main()
