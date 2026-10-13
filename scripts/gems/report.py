"""Fatback gems stage 5 report: status counts, second-pass verdicts, and the
vocal, region and decade balance of the verified pool, with and without the
Spotify condition.

Consumes scripts/gems/out/round2.json, scripts/gems/out/facts/ and
scripts/gems/cache/spotify.json (if present).
Run: python3 -m scripts.gems.report
"""

from collections import Counter
from pathlib import Path

from scripts.gems.shortlist import region_of
from scripts.recs import common

HERE = Path(__file__).resolve().parent
INSTR = {"instrumental", "mostly instrumental"}
ALIAS = {
    "United States": "US",
    "USA": "US",
    "United States of America": "US",
    "United Kingdom": "UK",
    "England": "UK",
    "Scotland": "UK",
    "Côte d'Ivoire": "Ivory Coast",
    "West Germany": "Germany",
    "East Germany": "German Democratic Republic (GDR)",
    "Trinidad and Tobago": "Trinidad & Tobago",
    "Democratic Republic of the Congo": "Zaire",
    "Soviet Union": "USSR",
    "Estonia": "Europe",
    "Yugoslavia (Serbia)": "Yugoslavia",
}


def region(r: dict) -> str:
    country = (r.get("origin_country") or "").strip()
    return region_of(ALIAS.get(country, country))


def summarize(label: str, group: list[dict], year_of: dict) -> None:
    n = len(group)
    print(f"\n== {label}: {n} albums")
    if not n:
        return
    vb = Counter(r.get("vocal_balance") for r in group)
    lenient = sum(vb[k] for k in INSTR)
    strict = sum(
        r.get("vocal_balance") in INSTR and r["vocal_check"] == "confirmed"
        for r in group
    )
    print(
        f"  instrumental-or-led {lenient} ({lenient / n:.0%}); second pass confirmed {strict} ({strict / n:.0%})"
    )
    print("  vocal", dict(vb.most_common()))
    print("  region", dict(Counter(region(r) for r in group).most_common()))
    print(
        "  instrumental-or-led by region",
        dict(
            Counter(
                region(r) for r in group if r.get("vocal_balance") in INSTR
            ).most_common()
        ),
    )
    decades = Counter()
    for r in group:
        y = str(r.get("original_year") or year_of[r["master_id"]] or "")[:4]
        decades[f"{int(y) // 10 * 10}s" if y.isdigit() else "?"] += 1
    print("  decade", dict(sorted(decades.items())))


def main() -> None:
    pool = common.load_json(HERE / "out" / "round2.json")
    year_of = {c["master_id"]: c["year"] for c in pool}
    facts_dir = HERE / "out" / "facts"
    rows = []
    for c in pool:
        path = facts_dir / f"{c['master_id']}.json"
        if not path.exists():
            continue
        r = common.load_json(path)
        check_path = facts_dir / f"{c['master_id']}.check.json"
        check = common.load_json(check_path) if check_path.exists() else {}
        r["verdict"] = check.get("verdict")
        r["vocal_check"] = str(check.get("fields", {}).get("vocal_balance", "")).split(
            " "
        )[0]
        rows.append(r)

    print(f"{len(pool)} in pool, {len(rows)} with facts")
    print("status", dict(Counter(r["status"] for r in rows)))
    ok = [r for r in rows if r["status"] == "ok"]
    print("second pass among ok", dict(Counter(r["verdict"] for r in ok)))
    summarize("ok", ok, year_of)

    spotify_path = HERE / "cache" / "spotify.json"
    if not spotify_path.exists():
        print("\nSpotify not done: cache/spotify.json missing")
        return
    matches = common.load_json(spotify_path)["matches"]
    summarize(
        "ok + Spotify matched",
        [r for r in ok if str(r["master_id"]) in matches],
        year_of,
    )


if __name__ == "__main__":
    main()
