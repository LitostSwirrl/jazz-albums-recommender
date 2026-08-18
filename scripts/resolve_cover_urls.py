#!/usr/bin/env python3
"""
Populate `coverUrl` for albums that lack one, using MusicBrainz + Cover Art Archive.

For each album without a coverUrl: search MusicBrainz release-groups by artist +
title, take the top match with score >= 90, confirm the Cover Art Archive has a
front image for that release-group, and write
`https://coverartarchive.org/release-group/<mbid>/front-500` as the coverUrl.
Those URLs are archive-backed, so `fetch_covers.py --site <id>` will then
self-host them. Unresolved albums are reported and written to a failures file;
they keep no coverUrl.

Run from the project root:
    python3 scripts/resolve_cover_urls.py --site funk
    python3 scripts/resolve_cover_urls.py --site funk --limit 5
"""

import argparse
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
UA = "FatbackFunkGuide/1.0 cover-resolve (+https://fatback-funk.web.app)"
MB_SEARCH = "https://musicbrainz.org/ws/2/release-group"
CAA = "https://coverartarchive.org/release-group/{mbid}/front-500"
MIN_SCORE = 90


def mb_lookup(session: requests.Session, artist: str, title: str):
    query = f'releasegroup:"{title}" AND artist:"{artist}" AND primarytype:album'
    resp = session.get(
        MB_SEARCH,
        params={"query": query, "fmt": "json", "limit": 5},
        timeout=(10, 30),
    )
    resp.raise_for_status()
    groups = resp.json().get("release-groups", [])
    for g in groups:
        if int(g.get("score", 0)) >= MIN_SCORE:
            return g["id"], g.get("title", ""), int(g["score"])
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve cover URLs via MusicBrainz.")
    parser.add_argument("--site", required=True, choices=["jazz", "funk"])
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    albums_path = ROOT / "src" / "sites" / args.site / "data" / "albums.json"
    failures_path = ROOT / "scripts" / f"resolve_cover_failures_{args.site}.json"
    albums = json.loads(albums_path.read_text(encoding="utf-8"))
    targets = [a for a in albums if not a.get("coverUrl")]
    if args.limit:
        targets = targets[: args.limit]
    print(f"{len(targets)} albums without coverUrl (of {len(albums)}).")

    session = requests.Session()
    session.headers.update({"User-Agent": UA})

    resolved = 0
    failures = []
    for i, album in enumerate(targets, 1):
        try:
            hit = mb_lookup(session, album["artist"], album["title"])
            time.sleep(1.1)
            if hit is None:
                failures.append({"id": album["id"], "reason": "no MB match >= 90"})
            else:
                mbid, mb_title, score = hit
                album["coverUrl"] = CAA.format(mbid=mbid)
                resolved += 1
        except Exception as exc:
            failures.append(
                {"id": album["id"], "reason": f"{type(exc).__name__}: {exc}"}
            )
            time.sleep(2)
        if i % 20 == 0 or i == len(targets):
            print(f"  {i}/{len(targets)}  resolved={resolved}", flush=True)

    albums_path.write_text(
        json.dumps(albums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Resolved {resolved}/{len(targets)}; albums.json updated.")
    if failures:
        failures_path.write_text(
            json.dumps(failures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Unresolved ({len(failures)}) -> {failures_path.relative_to(ROOT)}")
        for f in failures[:15]:
            print(f"  {f['id']}  {f['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
