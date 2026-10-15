"""Jazz gems: write the picks into the jazz site pack.

Every existing album that is not a pick becomes tier "anchor"; each pick with
a main-loop text becomes an album with tier "pick", its origin country, its
Spotify link and its anchor notes. Previous picks are replaced, so reruns are
idempotent; a returning pick keeps its coverUrl and albumsDetail entry.

Consumes scripts/gems/out/jazz/picks.json, out/dna.json, out/anchor_notes.json
(optional), out/field_resolutions.json (optional), cache/jazz/spotify.json and
src/sites/jazz/data/{eras,albums,albumsDetail}.json.
Produces src/sites/jazz/data/albums.json and albumsDetail.json.
Run: python3 -m scripts.gems.jazz.write_pack
"""

import json
import re
from collections import Counter
from pathlib import Path

from scripts.gems.integrate import COUNTRY, REGION_LABEL, display
from scripts.gems.jazz.era import assign_era
from scripts.gems.report import ALIAS
from scripts.gems.shortlist import region_of
from scripts.gems.sites import SITES
from scripts.recs import common


ISO_COUNTRY = {
    "GB": "United Kingdom",
    "DE": "Germany",
    "JP": "Japan",
    "BR": "Brazil",
    "NO": "Norway",
    "SE": "Sweden",
    "DK": "Denmark",
    "FR": "France",
    "IT": "Italy",
    "PL": "Poland",
    "AR": "Argentina",
    "FI": "Finland",
    "NL": "Netherlands",
    "IL": "Israel",
    "TN": "Tunisia",
    "AT": "Austria",
    "PK": "Pakistan",
    "CH": "Switzerland",
    "AM": "Armenia",
}


def country_and_region(raw: str) -> tuple[str, str]:
    raw = ISO_COUNTRY.get(raw, raw)
    country = COUNTRY.get(raw, raw)
    region = region_of(ALIAS.get(country, country))
    return country, REGION_LABEL.get(region, region)


def load_optional(path: Path) -> dict:
    return common.load_json(path) if path.exists() else {}


def dump(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def latin(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]", text))


def unique_id(base: str, taken: set[str]) -> str:
    candidate, n = base, 1
    while candidate in taken:
        n += 1
        candidate = f"{base}-{n}"
    return candidate


def main() -> None:
    site = SITES["jazz"]
    data = site.catalog.parent
    picks = common.load_json(site.out / "picks.json")
    dna = common.load_json(site.out / "dna.json")
    notes = load_optional(site.out / "anchor_notes.json")
    fixes = load_optional(site.out / "field_resolutions.json")
    matches = common.load_json(site.cache / "spotify.json")["matches"]
    eras = common.load_json(data / "eras.json")
    current = common.load_json(site.catalog)
    detail = common.load_json(data / "albumsDetail.json")

    kept = {
        a["discogsMasterId"]: (a.get("coverUrl"), detail.get(a["id"], {}))
        for a in current
        if a.get("tier") == "pick"
    }
    albums = [a for a in current if a.get("tier") != "pick"]
    for a in albums:
        a["tier"] = "anchor"
    anchor_ids = {a["id"] for a in albums}
    taken = set(anchor_ids)
    detail = {k: v for k, v in detail.items() if k in anchor_ids}

    skipped, bad_anchors = [], []
    for p in picks:
        mid = str(p["master_id"])
        if mid not in dna:
            skipped.append(mid)
            continue
        fix = fixes.get(mid, {})
        match = matches.get(mid, {})
        artist = fix.get("display_artist") or display(p["artist"])
        title = display(p["title"])
        if not latin(artist):
            artist = match["artists"].split(",")[0].strip()
        if not latin(title):
            title = match["name"]
        album_id = unique_id(common.slugify(f"{title} {artist}") or f"album-{mid}", taken)
        taken.add(album_id)
        year = fix.get("original_year", p["original_year"])
        raw_country = fix.get("origin_country", p["origin_country"])
        country, region = country_and_region(raw_country)
        master_id = fix.get("discogs_master_id", p["master_id"])
        cover, old_detail = kept.get(master_id, (None, {}))
        links = [{"id": n["id"], "note": n["note"]} for n in notes.get(mid, [])]
        bad_anchors += [n["id"] for n in links if n["id"] not in anchor_ids]
        albums.append(
            {
                "id": album_id,
                "title": title,
                "artist": artist,
                "artistId": common.slugify(artist) or f"artist-{mid}",
                "year": year,
                "label": fix.get("original_label") or p.get("original_label") or p["labels"][0],
                "era": assign_era(year, p["styles"], eras),
                "genres": [s.lower() for s in p["styles"]],
                "albumDNA": dna[mid]["text"],
                **({"coverUrl": cover} if cover else {}),
                "spotifyUrl": p["spotify_url"],
                "tier": "pick",
                "country": country,
                "region": region,
                **({"anchors": links} if links else {}),
                "discogsMasterId": master_id,
            }
        )
        detail[album_id] = old_detail

    if bad_anchors:
        raise ValueError(f"anchor ids that are not anchor albums: {sorted(set(bad_anchors))}")
    dump(site.catalog, albums)
    dump(data / "albumsDetail.json", detail)

    written = [a for a in albums if a["tier"] == "pick"]
    print(f"anchors {len(albums) - len(written)}, picks {len(written)}; skipped (no text) {skipped}")
    print(f"picks with anchors {sum('anchors' in a for a in written)}")
    print("era", dict(Counter(a["era"] for a in written).most_common()))


if __name__ == "__main__":
    main()
