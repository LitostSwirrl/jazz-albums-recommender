"""Gems stage 3b: build the site's cache/spotify.json without new API calls.

Albums whose searches are all in the HTTP cache are matched exactly as
spotify.py would match them. Albums that would need an uncached search are
matched from open.spotify.com web search results (out/spotify_web.json and
spotify_web2.json, collected while the API ban was on), run through the same
best_match and audit checks. Matches checked by eye where the matcher cannot
compare scripts (out/spotify_manual.json, each with its basis) override the
rest. Each match records its source.

Consumes the site's out/<list>, cache/scored.json, the spotify_tw HTTP cache,
out/facts, and optionally out/spotify_web.json, spotify_web2.json and
spotify_manual.json.
Produces the site's cache/spotify.json.
Run: python3 -m scripts.gems.spotify_merge [--site funk|jazz] [--list round2.json]
"""

import argparse
import hashlib
import json
import re

from scripts.gems import spotify as sp
from scripts.gems.sites import SITES
from scripts.recs import common


class Uncached(Exception):
    pass


def cache_only(bucket, url, params=None, headers=None, min_interval=0, **kw):
    key = hashlib.sha1(
        f"{url}?{json.dumps(params or {}, sort_keys=True)}".encode()
    ).hexdigest()
    if not (common.CACHE / "http" / bucket / f"{key}.json").exists():
        raise Uncached(key)
    return _real(
        bucket, url, params=params, headers=headers, min_interval=min_interval, **kw
    )


_real = common.cached_get_json


def web_items(results: list[dict]) -> list[dict]:
    items = []
    for r in results:
        lines = r["lines"]
        if not lines:
            continue
        meta = next((ln for ln in lines[1:] if "•" in ln), "")
        year, _, artists = meta.partition("•")
        if not year.strip().isdigit():
            year, artists = "", meta.split("•")[-1]
        items.append(
            {
                "id": r["href"].rsplit("/", 1)[-1],
                "name": lines[0],
                "artists": [
                    {"name": a.strip()} for a in re.split(r",\s*", artists) if a.strip()
                ],
                "release_date": year.strip(),
            }
        )
    return items


def load_optional(path) -> dict:
    return common.load_json(path) if path.exists() else {}


def main(site_id: str = "funk", list_name: str = "round2.json") -> None:
    site = SITES[site_id]
    sp._token["value"] = "cache-only"
    common.cached_get_json = cache_only
    scored = {
        c["master_id"]: c
        for c in common.load_json(site.cache / "scored.json")["candidates"]
    }
    web = load_optional(site.out / "spotify_web.json")
    for mid, entry in load_optional(site.out / "spotify_web2.json").items():
        web.setdefault(mid, {"results": []})
        web[mid]["results"] = web[mid]["results"] + entry["results"]
    manual = load_optional(site.out / "spotify_manual.json")
    matches, rejected, unresolved = {}, [], []
    for row in common.load_json(site.out / list_name):
        mid = str(row["master_id"])
        c = scored[row["master_id"]]
        facts = common.load_json(site.out / "facts" / f"{mid}.json")
        verified = facts.get("original_year")
        if isinstance(verified, int) and c.get("year") and verified < c["year"]:
            c = {**c, "year": verified}
        try:
            found, info, _ = sp.match(c)
            source = "api-cache"
        except Uncached:
            if mid not in web:
                unresolved.append(mid)
                continue
            items = web_items(web[mid]["results"])
            found, score = sp.best_match(
                items, sp.clean_artist(c["artist"]), sp.clean_title(c["title"])
            )
            info = f"{score:.3f}" if found else f"best title similarity {score:.2f}"
            if not found and (found := sp.loose_match(items, c["artist"], sp.clean_title(c["title"]))):
                info = "loose"
            if found and (reason := sp.audit(found, c)):
                found, info = None, reason
            source = "web"
        if found:
            matches[mid] = {
                "url": f"https://open.spotify.com/album/{found['id']}",
                "name": found["name"],
                "artists": ", ".join(a["name"] for a in found["artists"]),
                "release_date": found.get("release_date"),
                "score": info,
                "source": source,
            }
        else:
            rejected.append(
                {
                    "master_id": row["master_id"],
                    "artist": row["artist"],
                    "title": row["title"],
                    "reason": info,
                    "source": source,
                }
            )
    for mid, m in manual.items():
        matches[mid] = {**{k: m[k] for k in ("url", "name", "artists", "release_date")}, "score": "manual", "source": "manual", "basis": m["basis"]}
        rejected = [r for r in rejected if str(r["master_id"]) != mid]
        unresolved = [u for u in unresolved if u != mid]
    common.save_json(
        site.cache / "spotify.json",
        {
            "market": sp.MARKET,
            "matches": matches,
            "rejected": rejected,
            "unresolved": unresolved,
        },
    )
    by_source = {
        s: sum(m["source"] == s for m in matches.values()) for s in ("api-cache", "web")
    }
    print(
        f"matched {len(matches)} {by_source}, rejected {len(rejected)}, unresolved {len(unresolved)} {unresolved[:20]}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    parser.add_argument("--list", default="round2.json", help="file under the site's out/")
    args = parser.parse_args()
    main(args.site, args.list)
