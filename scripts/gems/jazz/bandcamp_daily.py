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
            if player.get("parent_tralbum_type") != "a":
                continue
            tracks = player.get("tracklist") or []
            artist = (tracks[0].get("artist") if tracks else "") or player.get("band_name") or ""
            title = player.get("title") or ""
            pair = (artist.strip(), title.strip())
            if pair[0] and pair[1] and pair not in found:
                found.append(pair)
    return found


def main() -> None:
    links: list[str] = []
    for page in range(1, MAX_INDEX_PAGES + 1):
        params = None if page == 1 else {"page": page}
        new = [u for u in article_links(_get(INDEX, params)) if u not in links]
        if not new:
            break
        links.extend(new)
    print(f"{len(links)} column articles")
    by_year: dict[str, int] = {}
    leads: list[dict] = []
    for url in links:
        try:
            albums = albums_in_article(_get(url))
        except requests.RequestException as exc:
            print(f"  skipped {url}: {type(exc).__name__}")
            continue
        year = url.rsplit("-", 1)[-1]
        by_year[year] = by_year.get(year, 0) + len(albums)
        leads.extend(lead(a, t, "bandcamp_daily", url) for a, t in albums)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    common.save_json(LEAD_FILES["bandcamp"], leads)
    print(f"{len(leads)} album leads by column year {dict(sorted(by_year.items()))}")


if __name__ == "__main__":
    main()
