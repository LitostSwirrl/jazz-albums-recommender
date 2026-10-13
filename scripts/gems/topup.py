"""Fatback gems stage 4b: instrumental top-up. The verified shortlist ran
vocal-heavy, so pick more unverified eligible albums that Discogs files as
jazz or library music with no vocal credit on the main release (77% of such
albums were instrumental in the first verification round, against 3-9% for
the rest).

Consumes scripts/gems/cache/scored.json and scripts/gems/out/facts/.
Produces scripts/gems/out/shortlist_topup.json.
Run: python3 -m scripts.gems.topup [--size 150]
"""

import argparse
from collections import Counter
from pathlib import Path

from scripts.gems.score import FUNK_FAMILY
from scripts.gems.shortlist import MAX_PER_ARTIST, region_of, weighted
from scripts.recs import common

HERE = Path(__file__).resolve().parent
JAZZ_STYLES = {"Library Music", "Soundtrack", "Fusion", "Jazz-Funk", "Soul-Jazz"}


def likely_instrumental(c: dict) -> bool:
    jazzy = "Jazz" in c["genres"] or bool(JAZZ_STYLES & set(c["styles"]))
    vocal = any("vocal" in (x.get("role") or "").lower() for x in c.get("credits", []))
    return jazzy and not vocal


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=150)
    args = parser.parse_args()

    scored = common.load_json(HERE / "cache" / "scored.json")["candidates"]
    verified = [
        common.load_json(p)
        for p in (HERE / "out" / "facts").glob("*.json")
        if not p.name.endswith(".check.json")
    ]
    done = {f["master_id"] for f in verified}
    per_artist = Counter(common.norm(f["artist"]) for f in verified)
    pool = sorted(
        (
            {
                **c,
                "region_guess": region_of(c.get("release_country") or c.get("country")),
                "weighted": round(weighted(c), 3),
            }
            for c in scored
            if c.get("passes_rating")
            and FUNK_FAMILY & set(c["styles"])
            and c["master_id"] not in done
            and likely_instrumental(c)
        ),
        key=lambda c: -c["weighted"],
    )
    picked = []
    for c in pool:
        if len(picked) >= args.size:
            break
        key = common.norm(c["artist"])
        if per_artist[key] >= MAX_PER_ARTIST:
            continue
        per_artist[key] += 1
        picked.append(c)

    out = HERE / "out" / "shortlist_topup.json"
    common.save_json(out, picked)
    print(f"pool {len(pool)}, picked {len(picked)} -> {out}")
    print("by region:", dict(Counter(c["region_guess"] for c in picked).most_common()))
    print(
        "by decade:",
        dict(sorted(Counter((c["year"] or 0) // 10 * 10 for c in picked).items())),
    )
    ws = [c["weighted"] for c in picked]
    print("weighted rating range:", min(ws), "-", max(ws))


if __name__ == "__main__":
    main()
