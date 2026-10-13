"""Fatback gems stage 1: harvest candidate albums from Discogs.

Sources: master search per funk-family style sorted by owner count (owner and
want counts come with each result), and full catalog sweeps of reissue labels
whose releases are traced back to their master album.

Produces candidates.json in the site's cache folder (scripts/gems/cache for
funk, scripts/gems/cache/jazz for jazz).
Run: python3 -m scripts.gems.harvest [--site funk|jazz]
"""

import argparse
import os
import re
import time
from collections import Counter

import requests

from scripts.gems.sites import FUNK_LABELS as LABELS  # noqa: F401
from scripts.gems.sites import FUNK_STYLES as STYLES  # noqa: F401
from scripts.gems.sites import SITES
from scripts.recs import common
from scripts.recs.fetch_discogs import clean_discogs_name

API = "https://api.discogs.com"
SEARCH = f"{API}/database/search"
OWNER_FLOOR = 500
RATE_LIMIT_RETRIES = 6
RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_PAGES = 100
YEARS = range(1955, 2026)

NON_ALBUM_TITLE = re.compile(
    r"\b(greatest hits|best of|the very best|anthology|collection|retrospective|essential|selected works|singles)\b",
    re.I,
)

OUT = SITES["funk"].cache / "candidates.json"


def _headers() -> dict:
    return {
        "Authorization": f"Discogs token={os.environ['DISCOGS_TOKEN']}",
        "User-Agent": "FatbackGems/1.0",
    }


def _get(url: str, params: dict | None = None) -> dict:
    for attempt in range(RATE_LIMIT_RETRIES):
        try:
            return common.cached_get_json(
                "discogs", url, params=params, headers=_headers(), min_interval=1.5
            )
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status not in RETRY_STATUSES or attempt == RATE_LIMIT_RETRIES - 1:
                raise
            time.sleep(60 if status == 429 else 10)
    raise RuntimeError("unreachable")


def split_title(full: str) -> tuple[str, str]:
    artist, _, title = full.partition(" - ")
    return clean_discogs_name(artist), title.strip()


def is_album(formats: list[str], title: str, artist: str) -> bool:
    if common.norm(artist) in {"various", "various artists"}:
        return False
    if any(
        f in {"Comp", "Compilation", "Single", "EP", "Promo", "Smplr"} for f in formats
    ):
        return False
    if NON_ALBUM_TITLE.search(title):
        return False
    return "Album" in formats or "LP" in formats


def entry_from_search(r: dict, source: str) -> dict | None:
    artist, title = split_title(r.get("title", ""))
    formats = r.get("format") or []
    if not artist or not title or not is_album(formats, title, artist):
        return None
    community = r.get("community") or {}
    return {
        "master_id": r["id"],
        "artist": artist,
        "title": title,
        "year": int(r["year"]) if str(r.get("year", "")).isdigit() else None,
        "country": r.get("country"),
        "genres": r.get("genre") or [],
        "styles": r.get("style") or [],
        "formats": formats,
        "labels": (r.get("label") or [])[:3],
        "have": community.get("have", 0),
        "want": community.get("want", 0),
        "sources": [source],
    }


def _search_pages(params: dict, source: str, stats: Counter) -> tuple[list[dict], bool]:
    found: list[dict] = []
    for page in range(1, MAX_PAGES + 1):
        data = _get(
            SEARCH,
            {
                **params,
                "type": "master",
                "sort": "have",
                "sort_order": "desc",
                "per_page": 100,
                "page": page,
            },
        )
        results = data.get("results", [])
        stats["search_calls"] += 1
        for r in results:
            if (r.get("community") or {}).get("have", 0) < OWNER_FLOOR:
                return found, True
            entry = entry_from_search(r, source)
            if entry:
                found.append(entry)
            else:
                stats["non_album_skipped"] += 1
        pagination = data["pagination"]
        if page >= pagination["pages"]:
            return found, pagination["items"] <= page * 100
    return found, False


def harvest_style(style: str, stats: Counter) -> list[dict]:
    found, reached_floor = _search_pages({"style": style}, f"style:{style}", stats)
    if reached_floor:
        print(f"style {style}: {len(found)} albums")
        return found
    print(f"style {style}: hit the 10,000-result cap above the floor, slicing by year")
    found = []
    for year in YEARS:
        sliced, sliced_floor = _search_pages(
            {"style": style, "year": year}, f"style:{style}", stats
        )
        if not sliced_floor:
            print(f"  WARNING {style} {year}: cap hit even in a single year")
        found.extend(sliced)
    print(f"style {style}: {len(found)} albums (year-sliced)")
    return found


def find_label(name: str) -> tuple[int, str] | None:
    target = common.norm(name)
    for r in _get(SEARCH, {"q": name, "type": "label"}).get("results", []):
        if common.norm(clean_discogs_name(r.get("title", ""))) == target:
            return r["id"], r["title"]
    return None


def label_albums(label_id: int, stats: Counter) -> dict[str, tuple[str, str]]:
    albums: dict[str, tuple[str, str]] = {}
    page = 1
    while True:
        data = _get(
            f"{API}/labels/{label_id}/releases", {"per_page": 100, "page": page}
        )
        stats["label_calls"] += 1
        for rel in data.get("releases", []):
            artist = clean_discogs_name(rel.get("artist", ""))
            title = (rel.get("title") or "").strip()
            formats = [f.strip() for f in (rel.get("format") or "").split(",")]
            if not is_album(formats + ["Album"], title, artist):
                continue
            albums.setdefault(common.norm_key(artist, title), (artist, title))
        if page >= data["pagination"]["pages"]:
            return albums
        page += 1


def resolve_master(artist: str, title: str, source: str) -> dict | None:
    data = _get(
        SEARCH,
        {"artist": artist, "release_title": title, "type": "master", "per_page": 5},
    )
    for r in data.get("results", []):
        entry = entry_from_search(r, source)
        if entry and common.norm_key(
            entry["artist"], entry["title"]
        ) == common.norm_key(artist, title):
            return entry
    return None


def passes_genre(entry: dict, genre: str | None) -> bool:
    return genre is None or genre in (entry.get("genres") or [])


def union_evidence(existing: dict, evidence: list[dict]) -> None:
    merged = existing.setdefault("evidence", [])
    seen = {(ev["source"], ev["url"]) for ev in merged}
    for ev in evidence:
        if (ev["source"], ev["url"]) not in seen:
            seen.add((ev["source"], ev["url"]))
            merged.append(ev)


def merge(pool: dict[int, dict], entries: list[dict]) -> None:
    for e in entries:
        existing = pool.get(e["master_id"])
        if existing:
            existing["sources"] = sorted(set(existing["sources"]) | set(e["sources"]))
            if e.get("evidence"):
                union_evidence(existing, e["evidence"])
            continue
        pool[e["master_id"]] = e


def harvest_leads(
    leads: list[dict],
    genre: str | None,
    pool: dict[int, dict],
    by_key: dict[str, dict],
    stats: Counter,
) -> list[dict]:
    unresolved: list[dict] = []
    for lead in leads:
        source = f"lead:{lead['evidence'][0]['source']}"
        key = common.norm_key(lead["artist"], lead["title"])
        if key in by_key:
            known = by_key[key]
            known["sources"] = sorted(set(known["sources"]) | {source})
            union_evidence(known, lead["evidence"])
            stats["leads_known"] += 1
            continue
        try:
            entry = resolve_master(lead["artist"], lead["title"], source)
        except requests.RequestException:
            stats["lead_errors"] += 1
            continue
        if not entry:
            stats["leads_unresolved"] += 1
            unresolved.append({"artist": lead["artist"], "title": lead["title"]})
            continue
        if entry["have"] < OWNER_FLOOR:
            stats["leads_below_floor"] += 1
            continue
        if not passes_genre(entry, genre):
            stats["leads_not_genre"] += 1
            continue
        entry["evidence"] = list(lead["evidence"])
        merge(pool, [entry])
        by_key[key] = pool[entry["master_id"]]
        stats["leads_resolved"] += 1
    return unresolved


def main(site_id: str = "funk") -> None:
    site = SITES[site_id]
    common.load_env()
    stats: Counter = Counter()
    pool: dict[int, dict] = {}

    for style in site.styles:
        found = harvest_style(style, stats)
        for e in found:
            if passes_genre(e, site.genre):
                merge(pool, [e])
            else:
                stats["not_genre"] += 1

    by_key = {common.norm_key(e["artist"], e["title"]): e for e in pool.values()}
    unresolved: list[dict] = []
    for name in site.labels:
        try:
            match = find_label(name)
        except requests.RequestException as exc:
            print(f"label {name}: lookup error {exc}, skipped")
            stats["labels_error"] += 1
            continue
        if not match:
            print(f"label {name}: NO EXACT MATCH, skipped")
            stats["labels_unmatched"] += 1
            continue
        label_id, matched = match
        try:
            albums = label_albums(label_id, stats)
        except requests.RequestException as exc:
            print(f"label {name}: request error {exc}, skipped")
            stats["labels_error"] += 1
            continue
        added = 0
        for key, (artist, title) in albums.items():
            if key in by_key:
                known = by_key[key]
                known["sources"] = sorted(set(known["sources"]) | {f"label:{name}"})
                continue
            try:
                entry = resolve_master(artist, title, f"label:{name}")
            except requests.RequestException:
                stats["resolve_errors"] += 1
                continue
            if not entry:
                stats["label_unresolved"] += 1
                unresolved.append({"label": name, "artist": artist, "title": title})
                continue
            if entry["have"] < OWNER_FLOOR:
                stats["label_below_floor"] += 1
                continue
            if not passes_genre(entry, site.genre):
                stats["not_genre"] += 1
                continue
            merge(pool, [entry])
            by_key[key] = pool[entry["master_id"]]
            added += 1
        print(
            f"label {name} -> Discogs #{label_id} '{matched}': {len(albums)} album titles, {added} new candidates"
        )

    if site.leads and site.leads.exists():
        leads = common.load_json(site.leads)
        leads_unresolved = harvest_leads(leads, site.genre, pool, by_key, stats)
        common.save_json(site.cache / "leads_unresolved.json", leads_unresolved)
        print(
            f"leads: {len(leads)} read,",
            {k: v for k, v in sorted(stats.items()) if k.startswith("lead")},
        )

    candidates = sorted(pool.values(), key=lambda e: -e["have"])
    out = site.cache / "candidates.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    common.save_json(out, candidates)
    common.save_json(site.cache / "label_unresolved.json", unresolved)
    by_source = Counter(s.split(":")[0] for e in candidates for s in e["sources"])
    print(f"\n{len(candidates)} candidates -> {out}")
    print("by source type:", dict(by_source))
    print("stats:", dict(stats), "| http:", dict(common.http_stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    main(parser.parse_args().site)
