"""Fatback gems stage 6: pick the final ~150 from the verified pool.

Eligible: facts status ok, second-pass verdict pass or fix, original album,
not in out/exclusions.json, at least MIN_FACTS facts that passed both checks,
and a Spotify match (unless --no-spotify, which previews the pick without it).
Fills, each by weighted rating: region floors outside North America and
Europe, decade floors, then instrumental-or-led picks up to the target share,
then the rest while the share holds. Two per artist at most.

Consumes scripts/gems/out/round2.json, out/facts/, out/quote_check.json,
out/exclusions.json, out/connections.json, cache/spotify.json.
Produces scripts/gems/out/picks.json.
Run: python3 -m scripts.gems.pick [--size 150] [--no-spotify | --spotify <matches file>]
"""

import argparse
from collections import Counter
from pathlib import Path

from scripts.gems.report import INSTR, region
from scripts.gems.shortlist import MAX_PER_ARTIST, weighted
from scripts.gems.usable import usable
from scripts.recs import common

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
MIN_FACTS = 3
INSTR_SHARE = 0.64
REGION_FLOOR = 15
DECADE_FLOOR = 5
FLOOR_REGIONS = ("Africa", "Latin America & Caribbean", "Asia & Middle East")


def decade(r: dict) -> str:
    y = str(r["original_year"] or r["year"])[:4]
    return f"{int(y) // 10 * 10}s" if y.isdigit() else "?"


def eligible(spotify: dict | None) -> tuple[list[dict], Counter]:
    exclusions = common.load_json(OUT / "exclusions.json")
    quotes = common.load_json(OUT / "quote_check.json")
    links = common.load_json(OUT / "connections.json")
    pool, dropped = [], Counter()
    for c in common.load_json(OUT / "round2.json"):
        mid = str(c["master_id"])
        record, check, keep = usable(mid, quotes)
        if record["status"] != "ok":
            continue
        reason = (
            "excluded"
            if mid in exclusions
            else "second pass"
            if check.get("verdict") not in {"pass", "fix"}
            else "not original"
            if not record.get("is_original_album")
            else f"under {MIN_FACTS} usable facts"
            if len(keep) < MIN_FACTS
            else "no Spotify match"
            if spotify is not None and mid not in spotify
            else None
        )
        if reason:
            dropped[reason] += 1
            continue
        pool.append(
            {
                **c,
                **{
                    k: record.get(k)
                    for k in (
                        "origin_country",
                        "original_year",
                        "original_label",
                        "vocal_balance",
                    )
                },
                "region": region(record),
                "instrumental": record.get("vocal_balance") in INSTR,
                "usable_facts": len(keep),
                "anchor_links": len({h["anchor"] for h in links.get(mid, [])}),
                "weighted": round(weighted(c), 3),
            }
        )
    for r in pool:
        r["decade"] = decade(r)
    pool.sort(key=lambda r: -r["weighted"])
    return pool, dropped


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=150)
    parser.add_argument("--no-spotify", action="store_true")
    parser.add_argument("--spotify", default=str(HERE / "cache" / "spotify.json"))
    args = parser.parse_args()

    spotify = (
        None
        if args.no_spotify
        else common.load_json(Path(args.spotify))["matches"]
    )
    pool, dropped = eligible(spotify)
    print(f"eligible {len(pool)}; dropped {dict(dropped)}")

    picked: list[dict] = []
    per_artist: Counter = Counter()

    def take(r: dict, why: str) -> bool:
        key = common.norm(r["artist"])
        if any(p["master_id"] == r["master_id"] for p in picked) or per_artist[key] >= MAX_PER_ARTIST or len(picked) >= args.size:
            return False
        picked.append({**r, "why": why})
        per_artist[key] += 1
        return True

    def fill(pred, n: int, why: str) -> None:
        have = sum(pred(p) for p in picked)
        for r in pool:
            if have >= n:
                return
            if pred(r) and take(r, why):
                have += 1

    for reg in FLOOR_REGIONS:
        fill(
            lambda r, reg=reg: r["region"] == reg, REGION_FLOOR, f"region floor: {reg}"
        )
    for dec in sorted({r["decade"] for r in pool}):
        fill(
            lambda r, dec=dec: r["decade"] == dec, DECADE_FLOOR, f"decade floor: {dec}"
        )
    target = round(args.size * INSTR_SHARE)
    fill(lambda r: r["instrumental"], target, "instrumental share")
    for r in pool:
        instr = sum(p["instrumental"] for p in picked)
        if not r["instrumental"] and (instr / (len(picked) + 1)) < INSTR_SHARE:
            continue
        take(r, "rating")

    common.save_json(OUT / "picks.json", picked)
    n = len(picked)
    instr = sum(p["instrumental"] for p in picked)
    print(f"picked {n}; instrumental-or-led {instr} ({instr / n:.0%})")
    print("region", dict(Counter(p["region"] for p in picked).most_common()))
    print("decade", dict(sorted(Counter(p["decade"] for p in picked).items())))
    print("vocal", dict(Counter(p["vocal_balance"] for p in picked).most_common()))
    print("with an anchor link", sum(p["anchor_links"] > 0 for p in picked))
    print(
        "weighted rating",
        min(p["weighted"] for p in picked),
        "-",
        max(p["weighted"] for p in picked),
    )


if __name__ == "__main__":
    main()
