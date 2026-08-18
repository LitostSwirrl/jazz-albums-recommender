import json
import os
import re
import time
from difflib import SequenceMatcher
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ALBUMS = ROOT / "src/sites/funk/data/albums.json"
OUT = ROOT / "scripts/out/fatback/spotify_links.json"


def load_env():
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def get_token():
    r = requests.post(
        "https://accounts.spotify.com/api/token",
        data={
            "grant_type": "client_credentials",
            "client_id": os.environ["SPOTIFY_CLIENT_ID"],
            "client_secret": os.environ["SPOTIFY_CLIENT_SECRET"],
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def norm(s):
    s = s.lower()
    s = re.sub(r"[‘’]", "'", s)
    s = re.sub(r"[–—]", "-", s)
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.strip()


def sim(a, b):
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def search(token, artist, title):
    r = requests.get(
        "https://api.spotify.com/v1/search",
        params={"q": f"album:{title} artist:{artist}", "type": "album", "limit": 10},
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    if r.status_code == 429:
        time.sleep(int(r.headers.get("Retry-After", 5)) + 1)
        return search(token, artist, title)
    r.raise_for_status()
    return r.json()["albums"]["items"]


def best_match(items, artist, title):
    scored = []
    for it in items:
        artists = ", ".join(a["name"] for a in it["artists"])
        t_sim = sim(it["name"], title)
        a_sim = max((sim(a["name"], artist) for a in it["artists"]), default=0)
        if norm(artist) in norm(artists) or a_sim >= 0.8:
            scored.append((t_sim, a_sim, it))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if scored and scored[0][0] >= 0.85:
        return scored[0][2], scored[0][0]
    return None, scored[0][0] if scored else 0


def main():
    load_env()
    token = get_token()
    albums = json.loads(ALBUMS.read_text())
    links = {}
    review = []
    for i, a in enumerate(albums):
        items = search(token, a["artist"], a["title"])
        match, score = best_match(items, a["artist"], a["title"])
        if not match:
            items = search(token, a["artist"].replace("&", "and"), a["title"])
            match, score = best_match(items, a["artist"], a["title"])
        if match:
            links[a["id"]] = {
                "url": f"https://open.spotify.com/album/{match['id']}",
                "name": match["name"],
                "artists": ", ".join(x["name"] for x in match["artists"]),
                "release_date": match.get("release_date"),
                "score": round(score, 3),
            }
        else:
            review.append(
                {
                    "id": a["id"],
                    "artist": a["artist"],
                    "title": a["title"],
                    "best_score": round(score, 3),
                    "candidates": [
                        {
                            "name": it["name"],
                            "artists": ", ".join(x["name"] for x in it["artists"]),
                            "id": it["id"],
                            "date": it.get("release_date"),
                        }
                        for it in items[:3]
                    ],
                }
            )
        time.sleep(0.15)
        if (i + 1) % 40 == 0:
            print(f"{i + 1}/{len(albums)}", flush=True)
    OUT.write_text(
        json.dumps({"links": links, "review": review}, indent=1, ensure_ascii=False)
    )
    print(f"done: {len(links)} matched, {len(review)} need review")


if __name__ == "__main__":
    main()
