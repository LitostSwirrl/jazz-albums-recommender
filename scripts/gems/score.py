"""Fatback gems stage 2: calibrate the owner cutoff on the anchors, then score
candidates inside the owner band with the main release's Discogs rating.

Consumes the site's candidates.json and its albums.json catalog.
Produces anchors.json and scored.json in the site's cache folder.
Run: python3 -m scripts.gems.score [--site funk|jazz] [--rate N] [--modern-from YEAR]
"""

import argparse
import statistics
from collections import Counter

import requests

from scripts.gems.harvest import API, OWNER_FLOOR, SEARCH, _get
from scripts.gems.sites import FUNK_FAMILY, SITES  # noqa: F401
from scripts.recs import common
from scripts.recs.fetch_discogs import clean_discogs_name

START_CUTOFF = 6000
MAX_ANCHOR_SHARE = 0.10
MIN_RATING = 4.2
MIN_VOTES = 15
ANCHOR_MASTER_OVERRIDES = {"live-at-the-apollo": 65036}


def compact(s: str) -> str:
    return common.norm(s).replace(" and ", " ").replace(" ", "")


def resolve_anchor(album: dict) -> dict | None:
    target_artist = compact(album["artist"])
    target_title = compact(common.norm_title(album["title"]))
    queries = [
        {"artist": album["artist"], "release_title": album["title"]},
        {"q": f"{album['artist']} {album['title']}"},
        {"q": album["title"]},
    ]
    matches: dict[int, dict] = {}
    for q in queries:
        try:
            results = _get(SEARCH, {**q, "type": "master", "per_page": 25}).get(
                "results", []
            )
        except requests.RequestException as exc:
            print(f"  anchor search error ({exc}), trying next query")
            continue
        for r in results:
            artist, _, title = r.get("title", "").partition(" - ")
            a = compact(clean_discogs_name(artist))
            t = compact(common.norm_title(title))
            if not (
                t == target_title
                or t.startswith(target_title)
                or target_title.startswith(t)
            ):
                continue
            if not a or not (target_artist in a or a in target_artist):
                continue
            matches[r["id"]] = {
                "id": album["id"],
                "master_id": r["id"],
                "matched": r["title"],
                "have": (r.get("community") or {}).get("have", 0),
                "exact": t == target_title,
            }
    if not matches:
        return None
    return max(matches.values(), key=lambda m: (m["exact"], m["have"]))


def override_anchor(album: dict) -> dict:
    master_id = ANCHOR_MASTER_OVERRIDES[album["id"]]
    master = _get(f"{API}/masters/{master_id}")
    title = f"{master['artists'][0]['name']} - {master['title']}"
    hit = _get(SEARCH, {"q": title, "type": "master", "per_page": 10}).get(
        "results", []
    )
    have = next((r["community"]["have"] for r in hit if r["id"] == master_id), None)
    return {
        "id": album["id"],
        "master_id": master_id,
        "matched": title,
        "have": have,
        "exact": True,
    }


def calibrate(
    catalog: list[dict], fixed_cutoff: int | None = None
) -> tuple[list[dict], int]:
    anchors: list[dict] = []
    for album in catalog:
        if album["id"] in ANCHOR_MASTER_OVERRIDES:
            anchors.append(override_anchor(album))
            continue
        match = resolve_anchor(album)
        if not match:
            print(f"  anchor unresolved: {album['artist']} - {album['title']}")
            anchors.append({"id": album["id"], "master_id": None, "have": None})
            continue
        anchors.append(match)
    haves = sorted(a["have"] for a in anchors if a["have"] is not None)
    allowed = int(len(haves) * MAX_ANCHOR_SHARE)
    cutoff = START_CUTOFF
    if fixed_cutoff is not None:
        cutoff = fixed_cutoff
    elif sum(h < cutoff for h in haves) > allowed:
        cutoff = haves[allowed]
    under = [a for a in anchors if a["have"] is not None and a["have"] < cutoff]
    print(f"\nanchors resolved {len(haves)}/{len(catalog)}")
    print(
        f"anchor owners: min {haves[0]}, p10 {haves[len(haves) // 10]}, median {statistics.median(haves)}, max {haves[-1]}"
    )
    if fixed_cutoff is not None:
        print(
            f"cutoff fixed by site config at {cutoff}; anchors under cutoff {len(under)} ({len(under) / len(haves):.1%})"
        )
    else:
        print(
            f"under {START_CUTOFF}: {sum(h < START_CUTOFF for h in haves)}; cutoff fixed at {cutoff}; anchors under cutoff {len(under)} ({len(under) / len(haves):.1%})"
        )
    for a in sorted(under, key=lambda a: a["have"]):
        print(f"  under cutoff: {a['matched']} ({a['have']})")
    return anchors, cutoff


def rate_entry(entry: dict, stats: Counter) -> None:
    try:
        master = _get(f"{API}/masters/{entry['master_id']}")
        release = _get(f"{API}/releases/{master['main_release']}")
    except (requests.RequestException, KeyError):
        stats["rate_errors"] += 1
        entry["rating"] = None
        return
    rating = (release.get("community") or {}).get("rating") or {}
    entry["main_release"] = master["main_release"]
    entry["rating"] = rating.get("average")
    entry["votes"] = rating.get("count", 0)
    entry["release_country"] = release.get("country")
    entry["credits"] = [
        {"name": c.get("name"), "id": c.get("id"), "role": c.get("role")}
        for c in release.get("extraartists", [])
    ]
    entry["passes_rating"] = (entry["rating"] or 0) >= MIN_RATING and entry[
        "votes"
    ] >= MIN_VOTES
    stats["rated"] += 1
    if stats["rated"] % 100 == 0:
        print(f"  rated {stats['rated']}")


def main(site_id: str = "funk", rate: int = 1000, modern_from: int = 1995) -> None:
    site = SITES[site_id]
    common.load_env()

    catalog = common.load_json(site.catalog)
    anchors, cutoff = calibrate(catalog, site.fixed_cutoff)
    common.save_json(site.cache / "anchors.json", {"cutoff": cutoff, "anchors": anchors})

    anchor_masters = {a["master_id"] for a in anchors if a["master_id"]}
    anchor_keys = {common.norm_key(a["artist"], a["title"]) for a in catalog}
    candidates = common.load_json(site.cache / "candidates.json")
    band = [
        c
        for c in candidates
        if OWNER_FLOOR <= c["have"] < cutoff
        and c["master_id"] not in anchor_masters
        and common.norm_key(c["artist"], c["title"]) not in anchor_keys
    ]
    by_want = sorted(band, key=lambda c: -c["want"])[:rate]
    by_ratio = sorted(band, key=lambda c: -(c["want"] / max(c["have"], 1)))[:rate]
    modern = [
        c
        for c in band
        if (c["year"] or 0) >= modern_from and site.family & set(c["styles"])
    ]
    with_evidence = [c for c in band if c.get("evidence")]
    to_rate = {c["master_id"]: c for c in by_want + by_ratio + modern + with_evidence}
    print(
        f"\n{len(candidates)} candidates, {len(band)} in owner band [{OWNER_FLOOR}, {cutoff}), rating {len(to_rate)} (incl. {len(modern)} from {modern_from} on)"
    )

    stats: Counter = Counter()
    for entry in to_rate.values():
        rate_entry(entry, stats)

    scored = sorted(to_rate.values(), key=lambda c: -(c.get("rating") or 0))
    common.save_json(
        site.cache / "scored.json",
        {"cutoff": cutoff, "band_size": len(band), "candidates": scored},
    )
    passing = [c for c in scored if c.get("passes_rating")]
    print(
        f"\nrated {stats['rated']}, errors {stats['rate_errors']}, passing rating gate {len(passing)}"
    )
    print(
        "passing by decade:",
        dict(sorted(Counter((c["year"] or 0) // 10 * 10 for c in passing).items())),
    )
    print(
        "passing by search country:",
        Counter(c["country"] for c in passing).most_common(20),
    )
    print("http:", dict(common.http_stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    parser.add_argument(
        "--rate", type=int, default=1000, help="candidates per ranking to rate"
    )
    parser.add_argument(
        "--modern-from",
        type=int,
        default=1995,
        help="also rate every band candidate in the site's style family from this year on",
    )
    args = parser.parse_args()
    main(args.site, args.rate, args.modern_from)
