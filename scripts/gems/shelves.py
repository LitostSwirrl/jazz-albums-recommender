"""Gems stage 8: build the home shelves from the picks.

Shelf titles, blurbs and item order are written by hand in the site's
out/shelves.json; this expands each item into the RecAlbum shape the Discover
section reads. Shelves with fewer than MIN_ITEMS items are dropped and listed.

Consumes the site's out/shelves.json and src/sites/<site>/data/albums.json.
Produces src/sites/<site>/data/recommendations.json and recCoverManifest.json.
Run: python3 -m scripts.gems.shelves [--site funk|jazz]
"""

import argparse
from datetime import date

from scripts.gems.sites import SITES
from scripts.recs import common

MIN_ITEMS = 5


def main(site_id: str = "funk") -> None:
    site = SITES[site_id]
    data = site.catalog.parent
    all_shelves = common.load_json(site.out / "shelves.json")
    picks = {
        a["id"]: a for a in common.load_json(site.catalog) if a.get("tier") == "pick"
    }
    unknown = [i for s in all_shelves for i in s["items"] if i not in picks]
    if unknown:
        raise SystemExit(f"not picks: {unknown}")
    shelves = [s for s in all_shelves if len(s["items"]) >= MIN_ITEMS]
    dropped = [
        f"{s['id']} ({len(s['items'])})"
        for s in all_shelves
        if len(s["items"]) < MIN_ITEMS
    ]

    albums = {}
    for item in dict.fromkeys(i for s in shelves for i in s["items"]):
        a = picks[item]
        albums[item] = {
            "id": item,
            "title": a["title"],
            "artist": a["artist"],
            "year": a["year"],
            "coverUrl": a.get("coverUrl"),
            "inCatalog": True,
            "catalogId": item,
            "spotifyUrl": a["spotifyUrl"],
            "score": 0,
            "reasons": [],
        }
    common.save_json(
        data / "recommendations.json",
        {
            "generated": date.today().isoformat(),
            "topPicks": [],
            "shelves": shelves,
            "albums": albums,
        },
    )
    common.save_json(
        data / "recCoverManifest.json",
        {k: v["coverUrl"] for k, v in sorted(albums.items()) if v["coverUrl"]},
    )
    print(
        f"{len(shelves)} shelves, {len(albums)} albums, {len(picks) - len(albums)} picks on no shelf"
    )
    if dropped:
        print(f"dropped under {MIN_ITEMS} picks: {', '.join(dropped)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    main(parser.parse_args().site)
