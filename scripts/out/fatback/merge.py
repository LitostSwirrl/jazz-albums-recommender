#!/usr/bin/env python3
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
DATA = ROOT / "src" / "sites" / "funk" / "data"

ERA_ORDER = [
    "soul-jazz-roots",
    "classic-funk",
    "jazz-funk",
    "pfunk-boogie",
    "rare-groove-revival",
    "new-pocket",
]
RANGES = {
    "soul-jazz-roots": (1956, 1966),
    "classic-funk": (1965, 1974),
    "jazz-funk": (1969, 1979),
    "pfunk-boogie": (1975, 1984),
    "rare-groove-revival": (1985, 2009),
    "new-pocket": (2010, 2026),
}
ERA_MOVES = {"mercy-mercy-mercy": "classic-funk"}

draft = json.loads((HERE / "catalog_draft.json").read_text())
inst_by_id = {a["id"]: a.get("inst") for a in draft if not a.get("existing")}
existing = json.loads((DATA / "albums.json").read_text())
existing_ids = {a["id"] for a in existing}

researched = []
for p in sorted((HERE / "albums").glob("batch_*.json")):
    researched.extend(json.loads(p.read_text()))

by_id = {a["id"]: a for a in researched}
draft_new_ids = [a["id"] for a in draft if not a.get("existing")]

problems = []
albums = list(existing)
for aid in draft_new_ids:
    r = by_id.get(aid)
    if r is None:
        problems.append(f"MISSING from worker output: {aid}")
        continue
    if not r.get("verified"):
        problems.append(
            f"UNVERIFIED: {aid} -- {r.get('reason', r.get('corrections', ''))}"
        )
        continue
    era = ERA_MOVES.get(aid, r["era"])
    lo, hi = RANGES[era]
    if not (lo <= r["year"] <= hi):
        problems.append(f"ERA CONFLICT unresolved: {aid} year={r['year']} era={era}")
        continue
    if not r.get("albumDNA") or len(r["albumDNA"]) < 80:
        problems.append(f"DNA too short: {aid}")
        continue
    albums.append(
        {
            "id": r["id"],
            "title": r["title"],
            "artist": r["artist"],
            "artistId": r["artistId"],
            "year": r["year"],
            "label": r["label"],
            "era": era,
            "genres": r["genres"],
            "albumDNA": r["albumDNA"],
        }
    )

dups = [i for i, c in Counter(a["id"] for a in albums).items() if c > 1]
if dups:
    problems.append(f"DUPLICATE ids: {dups}")

albums.sort(key=lambda a: (ERA_ORDER.index(a["era"]), a["year"], a["id"]))

artist_rows = []
for p in sorted((HERE / "artists").glob("artists_*.json")):
    artist_rows.extend(json.loads(p.read_text()))
arow = {r["id"]: r for r in artist_rows}

album_artist_ids = []
for a in albums:
    if a["artistId"] not in album_artist_ids:
        album_artist_ids.append(a["artistId"])

artists = []
for aid in album_artist_ids:
    r = arow.get(aid)
    if r is None:
        problems.append(f"ARTIST missing from worker output: {aid}")
        continue
    if r.get("birthYear") is None:
        problems.append(f"ARTIST no birthYear: {aid} ({r.get('notes', '')})")
    their = [a for a in albums if a["artistId"] == aid]
    eras = []
    for a in their:
        if a["era"] not in eras:
            eras.append(a["era"])
    eras.sort(key=ERA_ORDER.index)
    entry = {
        "id": aid,
        "name": r["name"],
        "birthYear": r.get("birthYear"),
        "instruments": r["instruments"],
        "eras": eras,
        "influences": [],
        "influencedBy": [],
        "keyAlbums": [a["id"] for a in sorted(their, key=lambda x: x["year"])],
    }
    if r.get("deathYear"):
        entry = {
            "id": aid,
            "name": r["name"],
            "birthYear": r.get("birthYear"),
            "deathYear": r["deathYear"],
            "instruments": r["instruments"],
            "eras": eras,
            "influences": [],
            "influencedBy": [],
            "keyAlbums": [a["id"] for a in sorted(their, key=lambda x: x["year"])],
        }
    artists.append(entry)
artists.sort(key=lambda x: x["id"])

if "--check" in sys.argv or problems:
    print(
        f"albums: {len(albums)} ({len(existing)} existing + {len(albums) - len(existing)} merged)"
    )
    print(f"artists: {len(artists)}")
    inst = Counter(inst_by_id.get(a["id"], "existing") for a in albums)
    print(f"inst mix: {dict(inst)}")
    for era in ERA_ORDER:
        print(f"  {era}: {sum(1 for a in albums if a['era'] == era)}")
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print(" -", p)
        sys.exit(1)

if "--check" in sys.argv:
    sys.exit(0)

(DATA / "albums.json").write_text(
    json.dumps(albums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
(DATA / "artists.json").write_text(
    json.dumps(artists, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
notes = {
    "albums": len(albums),
    "artists": len(artists),
    "instMix": dict(Counter(inst_by_id.get(a["id"], "existing") for a in albums)),
    "sources": {
        a["id"]: by_id[a["id"]].get("sources", []) for a in albums if a["id"] in by_id
    },
}
(HERE / "merge_report.json").write_text(
    json.dumps(notes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(f"WROTE albums.json ({len(albums)}) and artists.json ({len(artists)})")
