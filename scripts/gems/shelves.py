"""Fatback gems stage 8: build the home shelves from the picks.

Shelf titles, blurbs and item order are written by hand in out/shelves.json;
this expands each item into the RecAlbum shape the Discover section reads.

Consumes scripts/gems/out/shelves.json and src/sites/funk/data/albums.json.
Produces src/sites/funk/data/recommendations.json and recCoverManifest.json.
Run: python3 -m scripts.gems.shelves
"""

from datetime import date
from pathlib import Path

from scripts.recs import common

HERE = Path(__file__).resolve().parent
DATA = common.ROOT / "src" / "sites" / "funk" / "data"


def main() -> None:
    shelves = common.load_json(HERE / "out" / "shelves.json")
    picks = {
        a["id"]: a
        for a in common.load_json(DATA / "albums.json")
        if a.get("tier") == "pick"
    }
    unknown = [i for s in shelves for i in s["items"] if i not in picks]
    if unknown:
        raise SystemExit(f"not picks: {unknown}")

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
        DATA / "recommendations.json",
        {
            "generated": date.today().isoformat(),
            "topPicks": [],
            "shelves": shelves,
            "albums": albums,
        },
    )
    common.save_json(
        DATA / "recCoverManifest.json",
        {k: v["coverUrl"] for k, v in sorted(albums.items()) if v["coverUrl"]},
    )
    print(
        f"{len(shelves)} shelves, {len(albums)} albums, {len(picks) - len(albums)} picks on no shelf"
    )


if __name__ == "__main__":
    main()
