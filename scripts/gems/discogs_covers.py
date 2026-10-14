"""Fatback gems stage 7: Discogs cover fallback for picks MusicBrainz left bare.

After resolve_cover_urls.py, a pick still without coverUrl gets the primary
image of its Discogs master (the main release's front), and fetch_covers.py
then self-hosts it like the archive-backed covers. Discogs responses come from
the shared disk cache; the main release's year and country are printed so a
reissue standing in for the original can be caught by eye.

Consumes the site's src/sites/<site>/data/albums.json (picks with discogsMasterId).
Produces coverUrl on those picks in the same file.
Run: python3 -m scripts.gems.discogs_covers [--site funk|jazz]
"""

import argparse
import json

from scripts.gems.harvest import API, _get
from scripts.gems.sites import SITES
from scripts.recs import common


def main(site_id: str = "funk") -> None:
    catalog = SITES[site_id].catalog
    common.load_env()
    albums = common.load_json(catalog)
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
    catalog.write_text(
        json.dumps(albums, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        f"covered {len(bare) - len(missing)} of {len(bare)}; no Discogs image {missing}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    main(parser.parse_args().site)
