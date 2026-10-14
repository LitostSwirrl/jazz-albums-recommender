"""Fatback gems stage 6: write the picks into the funk site pack.

Every existing album becomes tier "anchor"; each pick becomes an album with
tier "pick", its origin country, its Spotify link, the main-loop text as
albumDNA and its anchor notes. Previous picks are replaced, so reruns are
idempotent; a returning pick keeps its coverUrl and albumsDetail entry
(Phase 5 covers and tracklists). Era comes from the year and whether Discogs
files it as jazz.

Consumes scripts/gems/out/picks.json, out/texts.json, out/anchor_notes.json,
out/field_resolutions.json, out/facts/, cache/spotify.json (or --spotify).
Produces src/sites/funk/data/albums.json and albumsDetail.json.
Run: python3 -m scripts.gems.integrate [--spotify <matches file>]
"""

import argparse
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote_plus

from scripts.gems.report import ALIAS
from scripts.gems.shortlist import region_of
from scripts.recs import common

HERE = Path(__file__).resolve().parent
DATA = common.ROOT / "src" / "sites" / "funk" / "data"
JAZZ_STYLES = {
    "Soul-Jazz",
    "Jazz-Funk",
    "Fusion",
    "Hard Bop",
    "Modal",
    "Contemporary Jazz",
}
COUNTRY = {
    "US": "United States",
    "USA": "United States",
    "UK": "United Kingdom",
    "England": "United Kingdom", "West Germany": "Germany", "Germany (band); recorded and released in New York": "Germany"}

REGION_LABEL = {"Other / unknown": "Other"}


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "untitled"


def display(name: str) -> str:
    name = name.split(" = ")[0].replace("*", "")
    return re.sub(r"\s*\(\d+\)", "", name).strip()


def era(year: int, styles: list[str]) -> str:
    jazz = bool(JAZZ_STYLES & set(styles))
    if year <= 1964 or (jazz and year <= 1966):
        return "soul-jazz-roots"
    if jazz and 1969 <= year <= 1979:
        return "jazz-funk"
    if year <= 1974:
        return "classic-funk"
    if year <= 1984:
        return "pfunk-boogie"
    return "rare-groove-revival" if year <= 2009 else "new-pocket"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spotify", default=str(HERE / "cache" / "spotify.json"))
    args = parser.parse_args()

    spotify = common.load_json(Path(args.spotify))["matches"]
    texts = common.load_json(HERE / "out" / "texts.json")
    notes = common.load_json(HERE / "out" / "anchor_notes.json")
    fixes = common.load_json(HERE / "out" / "field_resolutions.json")
    current = common.load_json(DATA / "albums.json")
    albums = [a for a in current if a.get("tier") != "pick"]
    detail = common.load_json(DATA / "albumsDetail.json")
    kept = {
        a["discogsMasterId"]: (a.get("coverUrl"), detail.get(a["id"], {}))
        for a in current
        if a.get("tier") == "pick"
    }
    for a in albums:
        a["tier"] = "anchor"
    taken = {a["id"] for a in albums}
    detail = {k: v for k, v in detail.items() if k in taken}

    missing = []
    for p in common.load_json(HERE / "out" / "picks.json"):
        mid = str(p["master_id"])
        if mid not in texts or mid not in spotify:
            missing.append(mid)
            continue
        facts = {
            **common.load_json(HERE / "out" / "facts" / f"{mid}.json"),
            **fixes.get(mid, {}),
        }
        artist = facts.get("display_artist") or display(p["artist"])
        title = display(p["title"])
        if not re.search(r"[A-Za-z]", artist):
            artist = spotify[mid]["artists"].split(",")[0].strip()
        if not re.search(r"[A-Za-z]", title):
            title = spotify[mid]["name"]
        album_id = slug(title)
        if album_id in taken:
            album_id = f"{album_id}-{slug(artist)}"
        taken.add(album_id)
        year = int(facts.get("original_year") or p["year"])
        master_id = facts.get("discogs_master_id", p["master_id"])
        country = COUNTRY.get(facts.get("origin_country"), facts.get("origin_country"))
        cover, old_detail = kept.get(master_id, (None, {}))
        albums.append(
            {
                "id": album_id,
                "title": title,
                "artist": artist,
                "artistId": slug(artist),
                "year": year,
                "label": facts.get("original_label") or p["labels"][0],
                "era": era(year, p["styles"]),
                "genres": [s.lower() for s in p["styles"][:3]],
                "albumDNA": texts[mid]["text"],
                **({"coverUrl": cover} if cover else {}),
                "spotifyUrl": spotify[mid]["url"],
                "youtubeUrl": f"https://www.youtube.com/results?search_query={quote_plus(f'{artist} {title} full album')}",
                "tier": "pick",
                "country": country,
                "region": REGION_LABEL.get(region := region_of(ALIAS.get(country, country)), region),
                "anchors": [
                    {"id": n["id"], "note": n["note"]} for n in notes.get(mid, [])
                ],
                "discogsMasterId": master_id,
            }
        )
        detail[album_id] = old_detail
    (DATA / "albums.json").write_text(json.dumps(albums, ensure_ascii=False, indent=2) + "\n")
    common.save_json(DATA / "albumsDetail.json", detail)
    picks = [a for a in albums if a["tier"] == "pick"]
    print(
        f"anchors {len(albums) - len(picks)}, picks {len(picks)}; skipped (no text or Spotify) {missing}"
    )


if __name__ == "__main__":
    main()
