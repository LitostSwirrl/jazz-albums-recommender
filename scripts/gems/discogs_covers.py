"""Fatback gems stage 7: Discogs cover fallback for picks MusicBrainz left bare.

After resolve_cover_urls.py, a pick still without coverUrl gets the primary
image of its Discogs master (the main release's front), and fetch_covers.py
then self-hosts it like the archive-backed covers. Discogs responses come from
the shared disk cache; the main release's year and country are printed so a
reissue standing in for the original can be caught by eye.

Consumes src/sites/funk/data/albums.json (picks with discogsMasterId).
Produces coverUrl on those picks in the same file.
Run: python3 -m scripts.gems.discogs_covers
"""

import json

from scripts.gems.harvest import API, _get
from scripts.gems.integrate import DATA
from scripts.recs import common


def main() -> None:
    common.load_env()
    albums = common.load_json(DATA / "albums.json")
    bare = [a for a in albums if a.get("tier") == "pick" and not a.get("coverUrl")]
    missing = []
    for a in bare:
        master = _get(f"{API}/masters/{a['discogsMasterId']}")
        release = _get(f"{API}/releases/{master['main_release']}")
        primary = [i for i in master.get("images", []) if i["type"] == "primary"]
        if not primary:
            missing.append(a["id"])
            continue
        a["coverUrl"] = primary[0]["uri"]
        print(
            f"{a['id']}: main release {release.get('released')} {release.get('country')}"
        )
    (DATA / "albums.json").write_text(
        json.dumps(albums, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        f"covered {len(bare) - len(missing)} of {len(bare)}; no Discogs image {missing}"
    )


if __name__ == "__main__":
    main()
