"""Fatback gems stage 5 prep: split the shortlist into verification batches,
pre-filled with what Discogs already gave us, skipping albums that already
have a facts file.

Consumes the site's out/shortlist.json (or another list via --list).
Produces the site's out/batches/batch_NN.json.
Run: python3 -m scripts.gems.batches [--site funk|jazz] [--list shortlist_topup.json] [--size 25]
"""

import argparse

from scripts.gems.sites import SITES
from scripts.recs import common


def brief(c: dict) -> dict:
    return {
        "master_id": c["master_id"],
        "artist": c["artist"],
        "title": c["title"],
        "year": c["year"],
        "labels": c["labels"],
        "pressing_country": c.get("release_country") or c.get("country"),
        "styles": c["styles"],
        "discogs_master_url": f"https://www.discogs.com/master/{c['master_id']}",
        "discogs_release_url": f"https://www.discogs.com/release/{c['main_release']}",
        "credits": [
            f"{x['name']} ({x['role']})" for x in c.get("credits", []) if x.get("name")
        ][:30],
        "discogs_owners": c["have"],
        "discogs_rating": c["rating"],
        "discogs_votes": c["votes"],
    }


def main(site_id: str = "funk", list_name: str = "shortlist.json", size: int = 25) -> None:
    out = SITES[site_id].out
    shortlist = common.load_json(out / list_name)
    facts = out / "facts"
    todo = [c for c in shortlist if not (facts / f"{c['master_id']}.json").exists()]
    batches = out / "batches"
    batches.mkdir(parents=True, exist_ok=True)
    for old in batches.glob("batch_*.json"):
        old.unlink()
    for i in range(0, len(todo), size):
        common.save_json(
            batches / f"batch_{i // size + 1:02d}.json",
            [brief(c) for c in todo[i : i + size]],
        )
    print(
        f"{len(shortlist)} shortlisted, {len(shortlist) - len(todo)} already verified, {len(todo)} in {-(-len(todo) // size)} batches -> {batches}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    parser.add_argument("--list", default="shortlist.json", help="file under the site's out/")
    parser.add_argument("--size", type=int, default=25)
    args = parser.parse_args()
    main(args.site, args.list, args.size)
