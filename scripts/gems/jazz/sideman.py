import requests

from scripts.gems.jazz.leads import CACHE_DIR, LEAD_FILES, lead
from scripts.recs import common
from scripts.recs.build_recommendations import is_performer_credit, usable_artists
from scripts.recs.fetch_discogs import API_BASE, _get, clean_discogs_name

TOP_ARTISTS = 100
MIN_OWNED = 2
MAX_PLAYERS = 150
MAX_PAGES = 5


def performers(release: dict, leader_norm: str) -> list[tuple[int, str]]:
    raw = list(release.get("extraartists", []))
    for track in release.get("tracklist", []):
        raw.extend(track.get("extraartists", []))
    out: list[tuple[int, str]] = []
    for c in raw:
        name = clean_discogs_name(c.get("name", ""))
        if not c.get("id") or not name or common.norm(name) == leader_norm:
            continue
        if not is_performer_credit(c):
            continue
        if (c["id"], name) not in out:
            out.append((c["id"], name))
    return out


def pick_players(appearances: dict[int, dict], min_owned: int, limit: int) -> list[dict]:
    eligible = [
        {"id": pid, **info} for pid, info in appearances.items() if len(info["owned"]) >= min_owned
    ]
    eligible.sort(key=lambda p: (-len(p["owned"]), p["name"]))
    return eligible[:limit]


def leader_masters(page: dict) -> list[dict]:
    return [
        {"id": r["id"], "artist": clean_discogs_name(r.get("artist", "")), "title": r.get("title", "")}
        for r in page.get("releases", [])
        if r.get("type") == "master" and r.get("role") == "Main"
    ]


def record_release(
    appearances: dict[int, dict], seen: set[int], release: dict, label: str, leader_norm: str
) -> bool:
    if release["id"] in seen:
        return False
    seen.add(release["id"])
    url = f"https://www.discogs.com/release/{release['id']}"
    for pid, name in performers(release, leader_norm):
        entry = appearances.setdefault(pid, {"name": name, "owned": [], "urls": []})
        entry["owned"].append(label)
        entry["urls"].append(url)
    return True


def _owned_release(artist: str, title: str) -> dict | None:
    target = common.norm_title(title)
    if not target:
        return None
    data = _get(
        f"{API_BASE}/database/search",
        {"artist": artist, "release_title": title, "type": "master", "per_page": 5},
    )
    for r in data.get("results", []):
        _, _, found = r.get("title", "").partition(" - ")
        if common.norm_title(found) == target:
            master = _get(f"{API_BASE}/masters/{r['id']}")
            return _get(f"{API_BASE}/releases/{master['main_release']}")
    return None


def main() -> None:
    common.load_env()
    profile = common.load_json(common.CACHE / "taste_profile.json")
    library = common.load_json(common.CACHE / "spotify_library.json")
    top = {a["norm"] for a in usable_artists(profile) if a["rank"] <= TOP_ARTISTS}
    owned = [
        (s["artists"][0], s["title"])
        for s in library["saved_albums"]
        if s.get("artists") and common.norm(s["artists"][0]) in top
    ]
    print(f"{len(owned)} owned albums by top-{TOP_ARTISTS} artists")
    appearances: dict[int, dict] = {}
    seen: set[int] = set()
    unresolved = 0
    for artist, title in owned:
        try:
            release = _owned_release(artist, title)
        except (requests.RequestException, KeyError):
            release = None
        if not release:
            unresolved += 1
            continue
        record_release(appearances, seen, release, f"{artist} — {title}", common.norm(artist))
    print(f"unresolved owned albums: {unresolved}")
    players = pick_players(appearances, MIN_OWNED, MAX_PLAYERS)
    print(f"{len(players)} players on ≥ {MIN_OWNED} owned albums")
    leads: list[dict] = []
    paging_failed = 0
    for p in players:
        note = f"{p['name']} plays on {p['owned'][0]}" + (f" and {p['owned'][1]}" if len(p["owned"]) > 1 else "")
        for page in range(1, MAX_PAGES + 1):
            try:
                data = _get(f"{API_BASE}/artists/{p['id']}/releases", {"per_page": 100, "page": page})
            except requests.RequestException:
                paging_failed += 1
                break
            for m in leader_masters(data):
                if common.norm(m["artist"]) != common.norm(p["name"]):
                    continue
                leads.append(lead(m["artist"], m["title"], "sideman", p["urls"][0], note))
            if page >= data.get("pagination", {}).get("pages", 1):
                break
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    common.save_json(LEAD_FILES["sideman"], leads)
    print(f"{len(leads)} sideman leads | players with failed paging: {paging_failed} | http {dict(common.http_stats)}")


if __name__ == "__main__":
    main()
