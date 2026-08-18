import json
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ALBUMS = ROOT / "src/sites/funk/data/albums.json"
OUT = ROOT / "scripts/out/fatback/tracklists.json"

UA = {"User-Agent": "SmackCatsFatback/1.0 (verblasst@icloud.com)"}
MB = "https://musicbrainz.org/ws/2"


def mb_get(path, params):
    for attempt in range(4):
        r = requests.get(
            f"{MB}{path}", params={**params, "fmt": "json"}, headers=UA, timeout=30
        )
        if r.status_code == 503:
            time.sleep(3 * (attempt + 1))
            continue
        r.raise_for_status()
        time.sleep(1.1)
        return r.json()
    raise RuntimeError(f"503 retries exhausted for {path}")


def norm(s):
    s = s.lower()
    s = re.sub(r"[‘’]", "'", s)
    s = re.sub(r"[“”]", '"', s)
    s = re.sub(r"[–—]", "-", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.strip()


def rg_from_cover(url):
    m = re.search(r"release-group/([0-9a-f-]{36})", url or "")
    return m.group(1) if m else None


def search_rg(artist, title):
    q = f'releasegroup:"{title}" AND artist:"{artist}" AND primarytype:album'
    data = mb_get("/release-group", {"query": q, "limit": 5})
    for rg in data.get("release-groups", []):
        if norm(rg["title"]) == norm(title):
            return rg["id"]
    groups = data.get("release-groups", [])
    return groups[0]["id"] if groups else None


def pick_release(releases):
    def key(rel):
        date = rel.get("date") or "9999"
        official = 0 if rel.get("status") == "Official" else 1
        country = 0 if rel.get("country") in ("US", "GB") else 1
        return (official, date, country)

    return sorted(releases, key=key)


def fetch_tracks(release_id):
    data = mb_get(f"/release/{release_id}", {"inc": "recordings"})
    tracks = []
    for medium in data.get("media", []):
        for t in medium.get("tracks", []):
            tracks.append(t.get("title") or t.get("recording", {}).get("title"))
    return [t for t in tracks if t]


def main():
    albums = json.loads(ALBUMS.read_text())
    out = {}
    mismatches = []
    failures = []
    for i, a in enumerate(albums):
        rg = rg_from_cover(a.get("coverUrl"))
        if not rg:
            rg = search_rg(a["artist"], a["title"])
        if not rg:
            failures.append({"id": a["id"], "reason": "no release-group found"})
            continue
        rg_data = mb_get(f"/release-group/{rg}", {"inc": "releases"})
        if norm(rg_data["title"]) != norm(a["title"]):
            mismatches.append(
                {"id": a["id"], "album": a["title"], "rgTitle": rg_data["title"]}
            )
        tracks = []
        release_used = None
        for rel in pick_release(rg_data.get("releases", []))[:3]:
            tracks = fetch_tracks(rel["id"])
            if tracks:
                release_used = {
                    "id": rel["id"],
                    "date": rel.get("date"),
                    "country": rel.get("country"),
                }
                break
        if not tracks:
            failures.append(
                {"id": a["id"], "reason": "no tracklist on first releases", "rg": rg}
            )
            continue
        out[a["id"]] = {
            "rg": rg,
            "rgTitle": rg_data["title"],
            "release": release_used,
            "tracks": tracks,
        }
        print(f"[{i + 1}/{len(albums)}] {a['id']}: {len(tracks)} tracks", flush=True)
    OUT.write_text(
        json.dumps(
            {"tracklists": out, "mismatches": mismatches, "failures": failures},
            indent=1,
            ensure_ascii=False,
        )
    )
    print(
        f"done: {len(out)} ok, {len(mismatches)} title mismatches, {len(failures)} failures"
    )
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
