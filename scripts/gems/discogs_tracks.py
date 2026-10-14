"""Fatback gems stage 7: Discogs tracklists where MusicBrainz misses the original.

After fetch_funk_tracklists.py, each pick's keyTracks are compared with the
tracklist of its Discogs master's main release (the original pressing; tracks
and index tracks, headings dropped, an LP-plus-CD list that repeats itself
cut to one copy). A pick with no
keyTracks, or with a different track count (MusicBrainz's earliest official
release with a tracklist is often a CD with bonus tracks, or a partial entry),
takes the Discogs list. Responses come from the shared disk cache.

Consumes the site's src/sites/<site>/data/albums.json, albumsDetail.json.
Produces keyTracks on those albumsDetail entries.
Run: python3 -m scripts.gems.discogs_tracks [--site funk|jazz]
"""

import argparse

from scripts.gems.harvest import API, _get
from scripts.gems.sites import SITES
from scripts.recs import common


def main(site_id: str = "funk") -> None:
    catalog = SITES[site_id].catalog
    detail_path = catalog.parent / "albumsDetail.json"
    common.load_env()
    detail = common.load_json(detail_path)
    picks = [a for a in common.load_json(catalog) if a.get("tier") == "pick"]
    missing = []
    replaced = 0
    for a in picks:
        master = _get(f"{API}/masters/{a['discogsMasterId']}")
        release = _get(f"{API}/releases/{master['main_release']}")
        tracks = [
            t["title"].strip()
            for t in release.get("tracklist", [])
            if t.get("type_") in ("track", "index") and t.get("title")
        ]
        half = len(tracks) // 2
        if half and tracks[:half] == tracks[half:]:
            tracks = tracks[:half]
        current = detail[a["id"]].get("keyTracks", [])
        if not tracks:
            if not current:
                missing.append(a["id"])
            continue
        if len(current) == len(tracks):
            continue
        detail[a["id"]]["keyTracks"] = tracks
        replaced += 1
        print(f"{a['id']}: {len(current)} -> {len(tracks)} tracks")
    common.save_json(detail_path, detail)
    print(
        f"took Discogs for {replaced} of {len(picks)}; no tracklist anywhere {missing}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    main(parser.parse_args().site)
