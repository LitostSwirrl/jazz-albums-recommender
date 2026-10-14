"""Fatback gems stage 3: find a direct Spotify album link (market TW) for
every candidate that passed the rating gate.

Reuses the title/artist similarity audit from scripts/fetch_funk_spotify.py and
adds edition-word, compilation and year checks. Every rejection is recorded
with its reason and the top Spotify results.

Consumes the site's cache/scored.json. Produces the site's cache/spotify.json.
Run: python3 -m scripts.gems.spotify [--site funk|jazz] [--list round2.json]
"""

import argparse
import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher

import requests

from scripts.fetch_funk_spotify import get_token
from scripts.gems.sites import SITES
from scripts.recs import common

MARKET = "TW"
EDITION_WORDS = {
    "live",
    "remix",
    "remixes",
    "remixed",
    "edits",
    "instrumentals",
    "dub",
    "sessions",
    "demos",
    "karaoke",
    "outtakes",
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", s).lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def sim(a: str, b: str) -> float:
    return max(
        SequenceMatcher(None, norm(a), norm(part)).ratio()
        for part in [b, *b.split(" = ")]
    )


def best_match(items: list[dict], artist: str, title: str) -> tuple[dict | None, float]:
    scored = []
    for it in items:
        artists = ", ".join(a["name"] for a in it["artists"])
        a_sim = max((sim(a["name"], artist) for a in it["artists"]), default=0)
        t_sim = sim(it["name"], title)
        non_latin = not re.search(r"[a-z]", norm(artist))
        if (
            any(norm(part) in norm(artists) for part in artist.split(" = "))
            or a_sim >= 0.8
            or (non_latin and t_sim >= 0.95)
        ):
            scored.append((t_sim, a_sim, it))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if scored and scored[0][0] >= 0.85:
        return scored[0][2], scored[0][0]
    return None, scored[0][0] if scored else 0


def clean_artist(name: str) -> str:
    name = re.sub(r"\(\d+\)", "", name).replace("*", "")
    return re.sub(r"\s+", " ", name).strip()


def clean_title(title: str) -> str:
    return re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", title).strip()


_token: dict[str, str] = {}


def search(query: str) -> list[dict]:
    params = {"q": query, "type": "album", "limit": 10, "market": MARKET}
    for attempt in range(2):
        if attempt or "value" not in _token:
            _token["value"] = get_token()
        try:
            data = common.cached_get_json(
                "spotify_tw",
                "https://api.spotify.com/v1/search",
                params=params,
                headers={"Authorization": f"Bearer {_token['value']}"},
                min_interval=2.0,
            )
            return data.get("albums", {}).get("items", [])
        except requests.HTTPError as exc:
            if exc.response is None or exc.response.status_code != 401 or attempt:
                raise
    return []


def audit(item: dict, candidate: dict) -> str | None:
    extra = set(norm(item["name"]).split()) - set(norm(candidate["title"]).split())
    if extra & EDITION_WORDS:
        return f"edition mismatch: {sorted(extra & EDITION_WORDS)}"
    if item.get("album_type") == "compilation" and norm(item["name"]) != norm(
        candidate["title"]
    ):
        return "spotify compilation"
    year = (item.get("release_date") or "")[:4]
    if year.isdigit() and candidate.get("year") and int(year) < candidate["year"] - 1:
        return f"predates original ({year} < {candidate['year']})"
    return None


ARTIST_FILLER = {"the", "and", "band", "group", "orchestra", "orchestre", "trio", "quartet", "quintet", "sextet", "ensemble", "his", "her", "their", "with", "feat", "featuring", "de", "du", "la", "le", "los", "las", "et", "e"}


def artist_words(name: str) -> set[str]:
    return {w for w in norm(name).split() if len(w) >= 4 and w not in ARTIST_FILLER}


def distinctive_word(artist: str) -> str:
    words = sorted(artist_words(artist), key=lambda w: (-len(w), w))
    return words[0] if words else artist


def loose_match(items: list[dict], artist: str, title: str) -> dict | None:
    wanted = artist_words(artist)
    for it in items:
        if sim(it["name"], title) < 0.95:
            continue
        names = " ".join(a["name"] for a in it["artists"])
        if wanted & artist_words(names):
            return it
    return None


def match(candidate: dict) -> tuple[dict | None, str, list[dict]]:
    artist = clean_artist(candidate["artist"])
    title = clean_title(candidate["title"])
    first_artist = re.split(r"\s+(?:/|&|And|With|Feat\.?)\s+", artist)[0]
    queries = [
        f"album:{title} artist:{artist}",
        f"album:{title} artist:{artist.replace('&', 'and')}",
        f"album:{title} artist:{first_artist}",
        f"{first_artist} {title}",
    ]
    seen: list[dict] = []
    last_reason = "no result"
    for query in dict.fromkeys(queries):
        items = search(query)
        seen.extend(items)
        found, score = best_match(items, first_artist, title)
        if not found:
            if items:
                last_reason = f"best title similarity {score:.2f}"
            continue
        reason = audit(found, candidate)
        if reason:
            last_reason = reason
            continue
        return found, f"{score:.3f}", seen
    items = search(f"{title} {distinctive_word(artist)}")
    seen.extend(items)
    found = loose_match(items, artist, title)
    if found and not audit(found, candidate):
        return found, "loose", seen
    return None, last_reason, seen


def main(site_id: str = "funk", list_name: str | None = None) -> None:
    site = SITES[site_id]
    common.load_env()
    scored = common.load_json(site.cache / "scored.json")["candidates"]
    passing = [c for c in scored if c.get("passes_rating")]
    if list_name:
        wanted = {c["master_id"] for c in common.load_json(site.out / list_name)}
        passing = [c for c in passing if c["master_id"] in wanted]
    matches: dict[str, dict] = {}
    rejected: list[dict] = []
    reasons: Counter = Counter()
    facts_dir = site.out / "facts"
    for i, c in enumerate(passing, 1):
        facts_path = facts_dir / f"{c['master_id']}.json"
        verified = common.load_json(facts_path).get("original_year") if facts_path.exists() else None
        if isinstance(verified, int) and c.get("year") and verified < c["year"]:
            c = {**c, "year": verified}
        found, info, seen = match(c)
        if found:
            matches[str(c["master_id"])] = {
                "url": f"https://open.spotify.com/album/{found['id']}",
                "name": found["name"],
                "artists": ", ".join(a["name"] for a in found["artists"]),
                "release_date": found.get("release_date"),
                "album_type": found.get("album_type"),
                "score": info,
            }
        else:
            reasons[info.split(":")[0].split(" (")[0]] += 1
            rejected.append(
                {
                    "master_id": c["master_id"],
                    "artist": c["artist"],
                    "title": c["title"],
                    "year": c["year"],
                    "reason": info,
                    "top_results": [
                        {
                            "name": it["name"],
                            "artists": ", ".join(a["name"] for a in it["artists"]),
                            "date": it.get("release_date"),
                        }
                        for it in seen[:3]
                    ],
                }
            )
        if i % 100 == 0:
            print(f"  {i}/{len(passing)}: {len(matches)} matched")
    common.save_json(
        site.cache / "spotify.json",
        {"market": MARKET, "matches": matches, "rejected": rejected},
    )
    print(f"\n{len(passing)} checked: {len(matches)} matched, {len(rejected)} rejected")
    print("rejection reasons:", dict(reasons.most_common()))
    print("http:", dict(common.http_stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    parser.add_argument("--list", help="only check albums in this file under the site's out/")
    args = parser.parse_args()
    main(args.site, args.list)
