"""Fatback gems stage 5 prep: split the shortlist into verification batches,
pre-filled with what Discogs already gave us, skipping albums that already
have a facts file.

Consumes scripts/gems/out/shortlist.json (or another list via --list).
Produces scripts/gems/out/batches/batch_NN.json.
Run: python3 -m scripts.gems.batches [--list shortlist_topup.json] [--size 25]
"""

import argparse
from pathlib import Path

from scripts.recs import common

OUT = Path(__file__).resolve().parent / "out"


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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", default="shortlist.json", help="file under out/")
    parser.add_argument("--size", type=int, default=25)
    args = parser.parse_args()

    shortlist = common.load_json(OUT / args.list)
    facts = OUT / "facts"
    todo = [c for c in shortlist if not (facts / f"{c['master_id']}.json").exists()]
    batches = OUT / "batches"
    batches.mkdir(parents=True, exist_ok=True)
    for old in batches.glob("batch_*.json"):
        old.unlink()
    for i in range(0, len(todo), args.size):
        common.save_json(
            batches / f"batch_{i // args.size + 1:02d}.json",
            [brief(c) for c in todo[i : i + args.size]],
        )
    print(
        f"{len(shortlist)} shortlisted, {len(shortlist) - len(todo)} already verified, {len(todo)} in {-(-len(todo) // args.size)} batches -> {batches}"
    )


if __name__ == "__main__":
    main()
