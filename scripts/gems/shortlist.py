"""Fatback gems stage 4: shortlist candidates that passed rating and Spotify,
carry a funk-family style, and spread across regions and decades: minimum
quotas for non-Western regions, the 1960s and 1990s, and modern records are
filled by rating first, then the rest of the list by rating.

Ranking uses a vote-weighted rating: (votes * rating + PRIOR_VOTES * PRIOR) /
(votes + PRIOR_VOTES). Region comes from the Discogs release country, which
for reissues can be the reissue's country; Phase 3 replaces it with origin.

Consumes scripts/gems/cache/scored.json and scripts/gems/cache/spotify.json.
Produces scripts/gems/out/shortlist.json.
Run: python3 -m scripts.gems.shortlist [--size 250]
"""

import argparse
from collections import Counter
from pathlib import Path

from scripts.gems.score import FUNK_FAMILY
from scripts.recs import common

HERE = Path(__file__).resolve().parent
PRIOR = 4.2
PRIOR_VOTES = 30
MAX_PER_ARTIST = 2
MAX_REGION_SHARE = 0.5
MODERN_FROM = 1995
MODERN_SLOTS = 40
REGION_FLOOR = 50
DECADE_FLOOR = 20
FLOOR_REGIONS = ("Africa", "Latin America & Caribbean", "Asia & Middle East")
FLOOR_DECADES = (1960, 1990)

REGIONS = {
    "North America": {"US", "Canada"},
    "Europe": {
        "UK",
        "France",
        "Italy",
        "Germany",
        "Netherlands",
        "Belgium",
        "Poland",
        "USSR",
        "Yugoslavia",
        "Spain",
        "Sweden",
        "Denmark",
        "Finland",
        "Norway",
        "Switzerland",
        "Austria",
        "Greece",
        "Portugal",
        "Czechoslovakia",
        "Hungary",
        "Europe",
        "Ireland",
        "German Democratic Republic (GDR)",
    },
    "Africa": {
        "Nigeria",
        "Ghana",
        "Zambia",
        "Ivory Coast",
        "Benin",
        "Dahomey",
        "Cameroon",
        "Ethiopia",
        "Kenya",
        "South Africa",
        "Senegal",
        "Mali",
        "Guinea",
        "Congo",
        "Zaire",
        "Zimbabwe",
        "Togo",
        "Burkina Faso",
        "Sierra Leone",
        "Angola",
        "Mozambique",
        "Madagascar",
    },
    "Latin America & Caribbean": {
        "Brazil",
        "Argentina",
        "Cuba",
        "Jamaica",
        "Colombia",
        "Peru",
        "Venezuela",
        "Mexico",
        "Panama",
        "Trinidad & Tobago",
        "Puerto Rico",
        "Chile",
        "Uruguay",
        "Ecuador",
        "Haiti",
        "Guadeloupe",
        "Martinique",
        "Barbados",
        "Suriname",
        "Dominican Republic",
        "Bolivia",
    },
    "Asia & Middle East": {
        "Japan",
        "Thailand",
        "Turkey",
        "India",
        "Indonesia",
        "South Korea",
        "Lebanon",
        "Egypt",
        "Iran",
        "Israel",
        "Philippines",
        "Malaysia",
        "Singapore",
        "Taiwan",
        "Hong Kong",
        "Cambodia",
        "Pakistan",
        "Algeria",
        "Morocco",
        "Tunisia",
    },
}


def region_of(country: str | None) -> str:
    for region, countries in REGIONS.items():
        if country in countries:
            return region
    return "Other / unknown"


def weighted(c: dict) -> float:
    return (c["votes"] * c["rating"] + PRIOR_VOTES * PRIOR) / (c["votes"] + PRIOR_VOTES)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=250)
    parser.add_argument(
        "--skip-spotify",
        action="store_true",
        help="provisional list while Spotify is unavailable; writes shortlist_provisional.json",
    )
    args = parser.parse_args()

    scored = common.load_json(HERE / "cache" / "scored.json")["candidates"]
    spotify = (
        {}
        if args.skip_spotify
        else common.load_json(HERE / "cache" / "spotify.json")["matches"]
    )
    eligible = [
        {
            **c,
            "spotify": spotify.get(str(c["master_id"])),
            "region_guess": region_of(c.get("release_country") or c.get("country")),
            "weighted": round(weighted(c), 3),
        }
        for c in scored
        if c.get("passes_rating")
        and (args.skip_spotify or str(c["master_id"]) in spotify)
        and FUNK_FAMILY & set(c["styles"])
    ]
    eligible.sort(key=lambda c: -c["weighted"])

    picked: list[dict] = []
    per_artist: Counter = Counter()
    per_region: Counter = Counter()
    region_cap = int(args.size * MAX_REGION_SHARE)

    chosen: set[int] = set()

    def take(c: dict) -> None:
        key = common.norm(c["artist"])
        if (
            c["master_id"] in chosen
            or per_artist[key] >= MAX_PER_ARTIST
            or per_region[c["region_guess"]] >= region_cap
        ):
            return
        picked.append(c)
        chosen.add(c["master_id"])
        per_artist[key] += 1
        per_region[c["region_guess"]] += 1

    def fill(test, quota: int) -> None:
        for c in eligible:
            if sum(test(p) for p in picked) >= quota:
                return
            if test(c):
                take(c)

    for region in FLOOR_REGIONS:
        fill(lambda c, r=region: c["region_guess"] == r, REGION_FLOOR)
    for decade in FLOOR_DECADES:
        fill(lambda c, d=decade: (c["year"] or 0) // 10 * 10 == d, DECADE_FLOOR)
    fill(lambda c: (c["year"] or 0) >= MODERN_FROM, MODERN_SLOTS)
    modern = [c for c in eligible if (c["year"] or 0) >= MODERN_FROM]
    for c in eligible:
        if len(picked) >= args.size:
            break
        take(c)

    out = (
        HERE
        / "out"
        / ("shortlist_provisional.json" if args.skip_spotify else "shortlist.json")
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    common.save_json(out, picked)
    print(
        f"eligible {len(eligible)} (passed rating + Spotify + funk-family style); shortlisted {len(picked)} -> {out}"
    )
    print("eligible modern (>= 1995):", len(modern))
    print("by region:", dict(per_region.most_common()))
    print(
        "by decade:",
        dict(sorted(Counter((c["year"] or 0) // 10 * 10 for c in picked).items())),
    )
    print(
        "by style:",
        Counter(
            s for c in picked for s in c["styles"] if s in FUNK_FAMILY
        ).most_common(),
    )
    print(
        "loose Spotify matches:",
        sum((c["spotify"] or {}).get("score") == "loose" for c in picked),
    )
    ws = [c["weighted"] for c in picked]
    print("weighted rating range:", min(ws), "-", max(ws))


if __name__ == "__main__":
    main()
