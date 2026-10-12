# Smack Cats Hidden Gems Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Smack Cats recommends ≥ 200 verified hidden-gem jazz albums, ordered by Joseph's taste, with every non-album feature switched off for the jazz site.

**Architecture:** Jazz-only lead sources (Bandcamp Daily, reddit gem threads, sideman trails) and the taste ordering are new modules under `scripts/gems/jazz/`. Harvest, scoring, Spotify check, verification, and the site's `tier`/`referencePages` machinery are shared with the Fatback gems work and are reused through a site parameter, never forked. Work runs in a git worktree on branch `feat/jazz-gems`, rebased onto `main` at each gate where the Fatback session has committed the shared part this plan consumes.

**Tech Stack:** Python 3.14 + requests + pytest (pipeline), React 19 + TypeScript strict + Vite + Tailwind (site), Discogs API, Spotify Web API, Firebase Hosting.

**Spec:** `docs/superpowers/specs/2026-10-12-hidden-gems-design.md` (shared contracts: `docs/superpowers/specs/2026-10-12-fatback-gems-design.md`)

## Global Constraints

- Gem definition (shared, verbatim): owners summed across all pressings below a cutoff calibrated on the site's canon (≤ 10% of canon under it); rating ≥ 4.2 from ≥ 15 votes; direct Spotify TW link; single-artist, no compilations/best-ofs; not in catalog. Jazz adds: Discogs genre `Jazz`; not owned.
- At most 3 picks per leader artist (`cap_key` from `scripts/recs/build_recommendations.py`).
- Every pick: Discogs release URL + ≥ 1 written source; a second independent pass re-checks.
- Never edit `scripts/gems/harvest.py`, `scripts/gems/score.py`, or any shared site file while the Fatback session is mid-phase; edits to them happen only inside a gate task after rebasing onto the Fatback commit.
- No code comments (only functional pragmas or one-line API-quirk notes).
- TypeScript strict, no `any`, `interface` over `type` except unions, early returns.
- Every changed UI surface handles loading, error, empty, success.
- Worker model floor: Sonnet 5.5. No Haiku anywhere, including the reddit extraction model.
- Published prose (album descriptions, shelf blurbs, site copy) is written in the main loop from verified facts, never delegated.
- Conventional Commits; every commit ends with:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_01TFnXZsGvBqkTijQpugbZob`
- Python tests: `python3 -m pytest scripts/gems/jazz/tests -q` and `python3 -m pytest scripts/recs/tests -q` (347 passing at plan time).

## Review Focus

1. A pick whose `artistId` has no entry in `artists.json` (most new artists): album page, cards, hero, search, and random picker must render, not crash or show an empty artist block. Test owned by Task D6 step 3.
2. A pick dated outside every era range (2026 Bandcamp releases) or inside two overlapping ranges (1958): era assignment must be deterministic and always a valid era id, or the site-pack validator fails the build. Test owned by Task A6.
3. Old jazz bookmarks (`/#/artist/miles-davis`, `/#/era/bebop`, `/#/paths`, `/#/influence`): must show the 404 page with working nav, not a blank screen. Test owned by Task D6 step 4.
4. Albums page with existing query params (`?era=hard-bop&q=blue`) combined with the Picks / All toggle: filters apply inside the selected pool and the toggle survives a reload and a shared link (`?show=all`). Test owned by Task D6 step 5.
5. The same album arriving from several sources (style search, a reissue label, and a sideman trail): one pick, with all evidence merged, never two cards. Test owned by Task A1 and Task B1.

---

## Part 0 — Setup

### Task 0: Worktree and shared caches

**Files:**
- Create: worktree `../jazz_albums_recommends-jazz-gems` on branch `feat/jazz-gems`
- Create (symlinks inside the worktree): `.env`, `scripts/recs/cache`, `scripts/gems/cache`
- Modify: `docs/superpowers/specs/2026-10-12-hidden-gems-progress.md`

- [ ] **Step 1: Create the worktree**

```bash
cd /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends
git worktree add ../jazz_albums_recommends-jazz-gems -b feat/jazz-gems main
mkdir -p scripts/gems/cache/jazz
```

- [ ] **Step 2: Link the gitignored caches and keys into the worktree**

```bash
MAIN=/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends
WT=/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems
ln -s "$MAIN/.env" "$WT/.env"
ln -s "$MAIN/scripts/recs/cache" "$WT/scripts/recs/cache"
mkdir -p "$WT/scripts/gems"
ln -s "$MAIN/scripts/gems/cache" "$WT/scripts/gems/cache"
ls -la "$WT/.env" "$WT/scripts/recs/cache" "$WT/scripts/gems/cache"
```

Expected: three symlinks pointing into the main tree.

- [ ] **Step 3: Confirm the baseline**

Run (in the worktree): `python3 -m pytest scripts/recs/tests -q`
Expected: `347 passed`

- [ ] **Step 4: Log in progress.md** that execution started, the worktree path, and the Fatback file hashes this plan was written against: `harvest.py 9d46c6f3f0a2159b801fda37d2cac61672150586`, `score.py 339c99f8ce8bcb021982507ea010e826c6b5c04b`.

---

## Part A — Jazz-only modules (no shared file touched; can run now)

### Task A1: Lead format and merge

**Files:**
- Create: `scripts/gems/__init__.py` (empty; identical to the Fatback file, so the later rebase does not conflict)
- Create: `scripts/gems/jazz/__init__.py` (empty)
- Create: `scripts/gems/jazz/leads.py`
- Create: `scripts/gems/jazz/tests/__init__.py` (empty)
- Test: `scripts/gems/jazz/tests/test_leads.py`

**Interfaces:**
- Produces: `lead(artist: str, title: str, source: str, url: str, note: str = "") -> dict` returning `{"artist", "title", "evidence": [{"source", "url", "note"}]}`; `merge_leads(*groups: list[dict]) -> list[dict]`; `CACHE_DIR: Path` (= `scripts/gems/cache/jazz`); `LEAD_FILES: dict[str, Path]` keyed `bandcamp`, `reddit`, `sideman`; `OUT: Path` (= `CACHE_DIR / "leads.json"`).

- [ ] **Step 1: Write the failing tests**

```python
from scripts.gems.jazz.leads import lead, merge_leads


def test_merge_joins_same_album_across_sources():
    a = [lead("Clifford Jordan", "Glass Bead Games", "bandcamp_daily", "https://x/1")]
    b = [lead("Clifford Jordan", "Glass Bead Games (Remastered)", "sideman", "https://x/2", "note")]
    merged = merge_leads(a, b)
    assert len(merged) == 1
    assert [e["source"] for e in merged[0]["evidence"]] == ["bandcamp_daily", "sideman"]


def test_merge_drops_duplicate_evidence():
    a = [lead("A", "T", "reddit_gem", "https://r/1")]
    merged = merge_leads(a, a)
    assert len(merged[0]["evidence"]) == 1


def test_merge_skips_blank_artist_or_title():
    assert merge_leads([lead("", "T", "s", "u"), lead("A", "  ", "s", "u")]) == []


def test_merge_does_not_mutate_inputs():
    a = [lead("A", "T", "s", "u1")]
    merge_leads(a, [lead("A", "T", "s", "u2")])
    assert len(a[0]["evidence"]) == 1
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_leads.py -q`
Expected: FAIL, `ModuleNotFoundError: scripts.gems.jazz.leads`

- [ ] **Step 3: Implement**

```python
from collections import Counter
from pathlib import Path

from scripts.recs import common

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache" / "jazz"
LEAD_FILES = {
    "bandcamp": CACHE_DIR / "leads_bandcamp.json",
    "reddit": CACHE_DIR / "leads_reddit.json",
    "sideman": CACHE_DIR / "leads_sideman.json",
}
OUT = CACHE_DIR / "leads.json"


def lead(artist: str, title: str, source: str, url: str, note: str = "") -> dict:
    return {
        "artist": artist.strip(),
        "title": title.strip(),
        "evidence": [{"source": source, "url": url, "note": note}],
    }


def merge_leads(*groups: list[dict]) -> list[dict]:
    by_key: dict[str, dict] = {}
    for group in groups:
        for item in group:
            if not common.norm(item["artist"]) or not common.norm_title(item["title"]):
                continue
            key = common.norm_key(item["artist"], item["title"])
            existing = by_key.get(key)
            if not existing:
                by_key[key] = {**item, "evidence": list(item["evidence"])}
                continue
            seen = {(e["source"], e["url"]) for e in existing["evidence"]}
            for e in item["evidence"]:
                if (e["source"], e["url"]) not in seen:
                    existing["evidence"].append(e)
                    seen.add((e["source"], e["url"]))
    return sorted(by_key.values(), key=lambda l: common.norm_key(l["artist"], l["title"]))


def main() -> None:
    groups = []
    for name, path in LEAD_FILES.items():
        if not path.exists():
            print(f"{name}: no file at {path}, skipped")
            continue
        group = common.load_json(path)
        print(f"{name}: {len(group)} leads")
        groups.append(group)
    merged = merge_leads(*groups)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    common.save_json(OUT, merged)
    by_source = Counter(e["source"] for l in merged for e in l["evidence"])
    print(f"{len(merged)} merged leads -> {OUT}; evidence by source {dict(by_source)}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run to verify pass**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_leads.py -q`
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add scripts/gems/__init__.py scripts/gems/jazz
git commit -m "feat(gems): jazz lead format and merge"
```

### Task A2: Bandcamp Daily jazz column leads

**Files:**
- Create: `scripts/gems/jazz/bandcamp_daily.py`
- Test: `scripts/gems/jazz/tests/test_bandcamp_daily.py`

**Interfaces:**
- Consumes: `lead`, `LEAD_FILES["bandcamp"]` from Task A1; `common.cached_get_json` (bucket `bandcamp_daily`, `as_text=True`).
- Produces: `article_links(index_html: str) -> list[str]`; `albums_in_article(article_html: str) -> list[tuple[str, str]]`; file `leads_bandcamp.json`.

Page structure verified 2026-10-12: index `https://daily.bandcamp.com/best-jazz` links articles as `href="/best-jazz/the-best-jazz-on-bandcamp-<month>-<year>"` and paginates with `?page=N`; each article embeds players as `data-player-infos="<HTML-escaped JSON list>"`, each entry carrying `parent_tralbum_type` (`"a"` = album), `title`, `band_name`, `tralbum_url`, and `tracklist[].artist`.

- [ ] **Step 1: Write the failing tests**

```python
import html
import json

from scripts.gems.jazz.bandcamp_daily import albums_in_article, article_links


def _player(**kw):
    base = {
        "parent_tralbum_type": "a",
        "title": "Cut You Where You Was",
        "band_name": "Henry Threadgill",
        "tralbum_url": "https://henrythreadgill.bandcamp.com/album/cut-you-where-you-was",
        "tracklist": [{"artist": "Henry Threadgill", "track_title": "Fluoroscope"}],
    }
    return {**base, **kw}


def _article(players):
    return f'<div data-player-infos="{html.escape(json.dumps(players))}"></div>'


def test_article_links_dedupes_and_absolutizes():
    page = (
        '<a href="/best-jazz/the-best-jazz-on-bandcamp-august-2026">x</a>'
        '<a href="/best-jazz/the-best-jazz-on-bandcamp-august-2026">y</a>'
        '<a href="/best-jazz/some-other-feature">z</a>'
    )
    assert article_links(page) == [
        "https://daily.bandcamp.com/best-jazz/the-best-jazz-on-bandcamp-august-2026"
    ]


def test_album_uses_track_artist_over_band_name():
    page = _article([_player(band_name="Fresh Sound Records")])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]


def test_album_falls_back_to_band_name_without_tracklist():
    page = _article([_player(tracklist=[])])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]


def test_non_album_players_are_skipped():
    page = _article([_player(parent_tralbum_type="t")])
    assert albums_in_article(page) == []


def test_same_album_twice_in_article_counts_once():
    page = _article([_player()]) + _article([_player()])
    assert albums_in_article(page) == [("Henry Threadgill", "Cut You Where You Was")]
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_bandcamp_daily.py -q`
Expected: FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Implement**

```python
import html
import json
import re

import requests

from scripts.gems.jazz.leads import CACHE_DIR, LEAD_FILES, lead
from scripts.recs import common

BASE = "https://daily.bandcamp.com"
INDEX = f"{BASE}/best-jazz"
ARTICLE_RE = re.compile(r'href="(/best-jazz/the-best-jazz-on-bandcamp-[a-z]+-\d{4})"')
PLAYER_RE = re.compile(r'data-player-infos="([^"]*)"')
HEADERS = {"User-Agent": "SmackCatsGems/1.0"}
MAX_INDEX_PAGES = 40


def _get(url: str, params: dict | None = None) -> str:
    return common.cached_get_json(
        "bandcamp_daily", url, params=params, headers=HEADERS, min_interval=2.0, as_text=True
    )


def article_links(index_html: str) -> list[str]:
    return sorted({BASE + path for path in ARTICLE_RE.findall(index_html)})


def albums_in_article(article_html: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for raw in PLAYER_RE.findall(article_html):
        for player in json.loads(html.unescape(raw)):
            if player.get("parent_tralbum_type") != "a":
                continue
            tracks = player.get("tracklist") or []
            artist = (tracks[0].get("artist") if tracks else "") or player.get("band_name") or ""
            title = player.get("title") or ""
            pair = (artist.strip(), title.strip())
            if pair[0] and pair[1] and pair not in found:
                found.append(pair)
    return found


def main() -> None:
    links: list[str] = []
    for page in range(1, MAX_INDEX_PAGES + 1):
        params = None if page == 1 else {"page": page}
        new = [u for u in article_links(_get(INDEX, params)) if u not in links]
        if not new:
            break
        links.extend(new)
    print(f"{len(links)} column articles")
    by_year: dict[str, int] = {}
    leads: list[dict] = []
    for url in links:
        try:
            albums = albums_in_article(_get(url))
        except requests.RequestException as exc:
            print(f"  skipped {url}: {type(exc).__name__}")
            continue
        year = url.rsplit("-", 1)[-1]
        by_year[year] = by_year.get(year, 0) + len(albums)
        leads.extend(lead(a, t, "bandcamp_daily", url) for a, t in albums)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    common.save_json(LEAD_FILES["bandcamp"], leads)
    print(f"{len(leads)} album leads by column year {dict(sorted(by_year.items()))}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests to verify pass**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_bandcamp_daily.py -q`
Expected: `5 passed`

- [ ] **Step 5: Live run**

Run: `python3 -m scripts.gems.jazz.bandcamp_daily`
Expected: article count and leads by year printed. If the earliest year printed is later than the column's actual start (older articles use a different slug), log the gap in progress.md; do not widen the regex without a verified older slug.

- [ ] **Step 6: Commit**

```bash
git add scripts/gems/jazz/bandcamp_daily.py scripts/gems/jazz/tests/test_bandcamp_daily.py
git commit -m "feat(gems): Bandcamp Daily jazz column leads"
```

### Task A3: Reddit gem-thread leads

**Files:**
- Create: `scripts/gems/jazz/reddit_gems.py`
- Test: `scripts/gems/jazz/tests/test_reddit_gems.py`

**Interfaces:**
- Consumes: `lead`, `LEAD_FILES["reddit"]`; cached `scripts/recs/cache/reddit_threads/<id>.json` (`{id, title, url, ...}`) and `reddit_extracted/<id>.json` (`[{artist, album}]`).
- Produces: `is_gem_thread(title: str) -> bool`; `leads_from_thread(thread: dict, mentions: list[dict]) -> list[dict]`; file `leads_reddit.json`.

At plan time only 1 of 383 cached threads matches ("What's your underrated Blue Note release?"). This task uses the cache only, per spec.

- [ ] **Step 1: Write the failing tests**

```python
from scripts.gems.jazz.reddit_gems import is_gem_thread, leads_from_thread


def test_gem_titles_match():
    for t in [
        "What's your underrated Blue Note release?",
        "Hidden gems from the 70s",
        "Overlooked ECM records",
        "Deep cuts you love",
        "Lesser-known hard bop",
        "Albums that are slept on",
    ]:
        assert is_gem_thread(t), t


def test_ordinary_titles_do_not_match():
    for t in ["Music room in Dave Brubeck's home", "Best Coltrane album?"]:
        assert not is_gem_thread(t), t


def test_leads_carry_thread_url_and_title():
    thread = {"title": "Underrated Blue Note", "url": "https://reddit.com/r/Jazz/x"}
    out = leads_from_thread(thread, [{"artist": "Andrew Hill", "album": "Smoke Stack"}])
    assert out[0]["artist"] == "Andrew Hill"
    assert out[0]["evidence"][0] == {
        "source": "reddit_gem",
        "url": "https://reddit.com/r/Jazz/x",
        "note": "Underrated Blue Note",
    }
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_reddit_gems.py -q`
Expected: FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Implement**

```python
import re

from scripts.gems.jazz.leads import CACHE_DIR, LEAD_FILES, lead
from scripts.recs import common

THREADS = common.CACHE / "reddit_threads"
EXTRACTED = common.CACHE / "reddit_extracted"
GEM_TITLE = re.compile(
    r"underrated|hidden gem|obscure|overlooked|deep cut|lesser[- ]known|under the radar|slept on",
    re.I,
)


def is_gem_thread(title: str) -> bool:
    return bool(GEM_TITLE.search(title or ""))


def leads_from_thread(thread: dict, mentions: list[dict]) -> list[dict]:
    return [
        lead(m.get("artist") or "", m.get("album") or "", "reddit_gem", thread["url"], thread["title"])
        for m in mentions
    ]


def main() -> None:
    leads: list[dict] = []
    threads = 0
    for path in sorted(THREADS.glob("*.json")):
        thread = common.load_json(path)
        if not is_gem_thread(thread.get("title", "")):
            continue
        threads += 1
        extracted = EXTRACTED / path.name
        if not extracted.exists():
            print(f"  no extraction for {path.name}, skipped")
            continue
        leads.extend(leads_from_thread(thread, common.load_json(extracted)))
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    common.save_json(LEAD_FILES["reddit"], leads)
    print(f"{threads} gem threads, {len(leads)} album leads")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests, then live run**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_reddit_gems.py -q` → `3 passed`
Run: `python3 -m scripts.gems.jazz.reddit_gems` → expected `1 gem threads, N album leads`; log N in progress.md.

- [ ] **Step 5: Commit**

```bash
git add scripts/gems/jazz/reddit_gems.py scripts/gems/jazz/tests/test_reddit_gems.py
git commit -m "feat(gems): reddit gem-thread leads from cache"
```

### Task A4: Sideman trails from the Spotify library

**Files:**
- Create: `scripts/gems/jazz/sideman.py`
- Test: `scripts/gems/jazz/tests/test_sideman.py`

**Interfaces:**
- Consumes: `fetch_discogs._get`, `fetch_discogs.API_BASE`, `fetch_discogs.clean_discogs_name`; `build_recommendations.is_performer_credit`, `build_recommendations.usable_artists`; cached `spotify_library.json` (`saved_albums[]: {title, artists[]}`) and `taste_profile.json`.
- Produces: `performers(release: dict, leader_norm: str) -> list[tuple[int, str]]`; `pick_players(appearances: dict[int, dict], min_owned: int, limit: int) -> list[dict]`; `leader_masters(page: dict) -> list[dict]`; file `leads_sideman.json`.

Scope: owned albums whose leader is in the top 100 of the taste profile (keeps Mahler and other non-jazz saves out and bounds Discogs calls). A player qualifies with ≥ 2 owned albums; at most 150 players.

- [ ] **Step 1: Write the failing tests**

```python
from scripts.gems.jazz.sideman import leader_masters, performers, pick_players


def test_performers_keep_players_drop_staff_and_leader():
    release = {
        "extraartists": [
            {"id": 1, "name": "Curtis Fuller", "role": "Trombone"},
            {"id": 2, "name": "Rudy Van Gelder", "role": "Recorded By"},
            {"id": 3, "name": "John Coltrane", "role": "Tenor Saxophone"},
        ],
        "tracklist": [{"extraartists": [{"id": 4, "name": "Paul Chambers", "role": "Bass"}]}],
    }
    assert performers(release, "john coltrane") == [(1, "Curtis Fuller"), (4, "Paul Chambers")]


def test_performers_skip_missing_id():
    release = {"extraartists": [{"name": "X", "role": "Piano"}]}
    assert performers(release, "") == []


def test_pick_players_threshold_and_order():
    appearances = {
        1: {"name": "A", "owned": ["o1", "o2", "o3"]},
        2: {"name": "B", "owned": ["o1"]},
        3: {"name": "C", "owned": ["o1", "o2"]},
    }
    picked = pick_players(appearances, min_owned=2, limit=150)
    assert [p["id"] for p in picked] == [1, 3]


def test_leader_masters_keep_main_role_masters_only():
    page = {
        "releases": [
            {"id": 10, "type": "master", "role": "Main", "artist": "Curtis Fuller", "title": "Blues-ette"},
            {"id": 11, "type": "release", "role": "Main", "artist": "Curtis Fuller", "title": "x"},
            {"id": 12, "type": "master", "role": "Appearance", "artist": "Other", "title": "y"},
        ]
    }
    assert leader_masters(page) == [{"id": 10, "artist": "Curtis Fuller", "title": "Blues-ette"}]
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_sideman.py -q`
Expected: FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Implement**

```python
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


def _owned_release(artist: str, title: str) -> dict | None:
    data = _get(
        f"{API_BASE}/database/search",
        {"artist": artist, "release_title": title, "type": "master", "per_page": 5},
    )
    for r in data.get("results", []):
        _, _, found = r.get("title", "").partition(" - ")
        if common.norm_title(found) == common.norm_title(title):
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
    unresolved = 0
    for artist, title in owned:
        try:
            release = _owned_release(artist, title)
        except (requests.RequestException, KeyError):
            release = None
        if not release:
            unresolved += 1
            continue
        label = f"{artist} — {title}"
        url = f"https://www.discogs.com/release/{release['id']}"
        for pid, name in performers(release, common.norm(artist)):
            entry = appearances.setdefault(pid, {"name": name, "owned": [], "urls": []})
            if label not in entry["owned"]:
                entry["owned"].append(label)
                entry["urls"].append(url)
    print(f"unresolved owned albums: {unresolved}")
    players = pick_players(appearances, MIN_OWNED, MAX_PLAYERS)
    print(f"{len(players)} players on ≥ {MIN_OWNED} owned albums")
    leads: list[dict] = []
    for p in players:
        note = f"{p['name']} plays on {p['owned'][0]}" + (f" and {p['owned'][1]}" if len(p["owned"]) > 1 else "")
        for page in range(1, MAX_PAGES + 1):
            try:
                data = _get(f"{API_BASE}/artists/{p['id']}/releases", {"per_page": 100, "page": page})
            except requests.RequestException:
                break
            for m in leader_masters(data):
                if common.norm(m["artist"]) != common.norm(p["name"]):
                    continue
                leads.append(lead(m["artist"], m["title"], "sideman", p["urls"][0], note))
            if page >= data.get("pagination", {}).get("pages", 1):
                break
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    common.save_json(LEAD_FILES["sideman"], leads)
    print(f"{len(leads)} sideman leads | http {dict(common.http_stats)}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests to verify pass**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_sideman.py -q`
Expected: `4 passed`

- [ ] **Step 5: Live run (background; Discogs-bound, expect 30–60 min cold)**

Run: `python3 -m scripts.gems.jazz.sideman`
Expected: owned count, unresolved count, player count, lead count printed. Log all four in progress.md. Then run `python3 -m scripts.gems.jazz.leads` and log the merged count and evidence-by-source.

- [ ] **Step 6: Commit**

```bash
git add scripts/gems/jazz/sideman.py scripts/gems/jazz/tests/test_sideman.py
git commit -m "feat(gems): sideman-trail leads from the Spotify library"
```

### Task A5: Taste ordering with the existing affinity math

**Files:**
- Modify: `scripts/recs/build_recommendations.py` (extract the affinity block of `score_candidate`, lines ~733–769 at plan time, into `affinity_parts`)
- Create: `scripts/gems/jazz/order.py`
- Test: `scripts/gems/jazz/tests/test_order.py`; regression: `scripts/recs/tests/test_scoring.py` (unchanged, must stay green)

**Interfaces:**
- Consumes: `build_recommendations.Context`, `build_context`, `cap_key`, `AF`.
- Produces: `affinity_parts(artist: str, release: dict | None, cand_labels: list[str], ctx: Context) -> dict` with keys `pa, artist_c, perf_credits, credit_norms, sideman_c, shared_list, best_label, best_count, label_c, sim, similar_c, tags_c, affinity`; `order_picks(candidates: list[dict], ctx: Context, cap: int = 3) -> list[dict]` (adds `affinity: float`, sorted by affinity desc, then fewer owners, then norm_key).

- [ ] **Step 1: Write the failing tests**

```python
from scripts.gems.jazz.order import order_picks
from scripts.recs.build_recommendations import build_context

PROFILE = {
    "artists": [
        {"name": "Grant Green", "norm": "grant green", "score": 100.0, "rank": 1},
        {"name": "Curtis Fuller", "norm": "curtis fuller", "score": 10.0, "rank": 2},
    ],
    "labels": [{"name": "Blue Note", "count": 8}],
    "styles": [],
}
LASTFM = {"similar": {}, "artist_tags": {}}


def _ctx():
    return build_context(PROFILE, LASTFM, {}, {})


def _cand(artist, title, have=1000, labels=None, credits=None):
    return {"artist": artist, "title": title, "have": have, "labels": labels or [], "credits": credits or []}


def test_loved_artist_ranks_first():
    out = order_picks([_cand("Nobody", "X"), _cand("Grant Green", "Y")], _ctx())
    assert [c["artist"] for c in out] == ["Grant Green", "Nobody"]


def test_label_affinity_beats_none():
    out = order_picks([_cand("A", "X"), _cand("B", "Y", labels=["Blue Note"])], _ctx())
    assert out[0]["artist"] == "B"


def test_tie_breaks_on_fewer_owners():
    out = order_picks([_cand("A", "X", have=4000), _cand("B", "Y", have=900)], _ctx())
    assert out[0]["artist"] == "B"


def test_cap_three_per_artist_across_spellings():
    cands = [_cand("Pat Metheny Group", f"T{i}") for i in range(2)] + [
        _cand("Pat Metheny", f"U{i}") for i in range(3)
    ]
    out = order_picks(cands, _ctx())
    assert len(out) == 3


def test_affinity_field_added():
    out = order_picks([_cand("Grant Green", "Y")], _ctx())
    assert out[0]["affinity"] > 0
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_order.py -q`
Expected: FAIL, `ModuleNotFoundError: scripts.gems.jazz.order`

- [ ] **Step 3: Extract `affinity_parts` in `build_recommendations.py`**

Add above `score_candidate`:

```python
def affinity_parts(artist: str, release: dict | None, cand_labels: list[str], ctx: Context) -> dict:
    art_norm = common.norm(artist)
    pa = ctx.by_norm.get(art_norm)
    artist_c = (pa["score"] / ctx.max_affinity) if pa else 0.0
    perf_credits = performer_credits(release)
    credit_norms = {common.norm(n) for n in perf_credits}
    sideman_c = min(1.0, len(credit_norms & ctx.top50_norms) / 5)
    shared_list = shared_sidemen(release, ctx.profile)
    best_label, best_count = None, 0
    for label in cand_labels:
        count = ctx.label_map.get(label, 0)
        if count > best_count:
            best_count, best_label = count, label
    label_c = min(1.0, best_count / 8)
    sim = best_similar_seed(artist, ctx.lastfm, ctx.profile)
    similar_c = sim[0] if sim else 0.0
    cand_tags = set(ctx.lastfm["artist_tags"].get(art_norm, []))
    union = cand_tags | ctx.top15_tags
    tags_c = (len(cand_tags & ctx.top15_tags) / len(union)) if union else 0.0
    affinity = (
        AF["artist"] * artist_c
        + AF["sideman"] * sideman_c
        + AF["label"] * label_c
        + AF["similar"] * similar_c
        + AF["tags"] * tags_c
    )
    return {
        "pa": pa,
        "artist_c": artist_c,
        "perf_credits": perf_credits,
        "credit_norms": credit_norms,
        "sideman_c": sideman_c,
        "shared_list": shared_list,
        "best_label": best_label,
        "best_count": best_count,
        "label_c": label_c,
        "sim": sim,
        "similar_c": similar_c,
        "tags_c": tags_c,
        "affinity": affinity,
    }
```

In `score_candidate`, keep the `cand_labels` selection exactly as it is (the `if repr_release: ... elif in_catalog ...` block), replace the block from `pa = ctx.by_norm.get(art_norm)` through the `affinity = (...)` sum with:

```python
    parts = affinity_parts(artist, repr_release, cand_labels, ctx)
    pa, artist_c = parts["pa"], parts["artist_c"]
    perf_credits, credit_norms = parts["perf_credits"], parts["credit_norms"]
    sideman_c, shared_list = parts["sideman_c"], parts["shared_list"]
    best_label, best_count, label_c = parts["best_label"], parts["best_count"], parts["label_c"]
    sim, similar_c, tags_c = parts["sim"], parts["similar_c"], parts["tags_c"]
    affinity = parts["affinity"]
```

The `cand_labels` block must move above this call (it currently sits between the sideman and label lines). Then grep `score_candidate` for every remaining use of `cand_tags` and `union`; if any remain, add them to the returned dict and bind them the same way.

- [ ] **Step 4: Regression check**

Run: `python3 -m pytest scripts/recs/tests -q`
Expected: `347 passed` (no test changed)

- [ ] **Step 5: Implement `order.py`**

```python
from collections import Counter

from scripts.recs import common
from scripts.recs.build_recommendations import Context, affinity_parts, cap_key


def order_picks(candidates: list[dict], ctx: Context, cap: int = 3) -> list[dict]:
    scored = []
    for c in candidates:
        release = {"credits": c.get("credits") or [], "labels": c.get("labels") or []}
        aff = affinity_parts(c["artist"], release, c.get("labels") or [], ctx)["affinity"]
        scored.append((round(aff, 6), c))
    scored.sort(key=lambda t: (-t[0], t[1]["have"], common.norm_key(t[1]["artist"], t[1]["title"])))
    counts: Counter = Counter()
    out: list[dict] = []
    for aff, c in scored:
        key = cap_key(c["artist"])
        if counts[key] >= cap:
            continue
        counts[key] += 1
        out.append({**c, "affinity": aff})
    return out
```

- [ ] **Step 6: Run to verify pass**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_order.py scripts/recs/tests -q`
Expected: `352 passed`

- [ ] **Step 7: Commit**

```bash
git add scripts/recs/build_recommendations.py scripts/gems/jazz/order.py scripts/gems/jazz/tests/test_order.py
git commit -m "refactor(recs): extract affinity_parts; feat(gems): taste ordering for jazz picks"
```

### Task A6: Era assignment by year and style

**Files:**
- Create: `scripts/gems/jazz/era.py`
- Test: `scripts/gems/jazz/tests/test_era.py`

**Interfaces:**
- Consumes: `src/sites/jazz/data/eras.json` (`[{id, years: [start, end]}]`).
- Produces: `assign_era(year: int, styles: list[str], eras: list[dict]) -> str`.

Ranges at plan time overlap (bebop 1940–55, cool 1949–60, hard bop 1953–65, free 1958–70) and end at 2025.

- [ ] **Step 1: Write the failing tests**

```python
import json
from pathlib import Path

from scripts.gems.jazz.era import assign_era

ERAS = json.loads(
    (Path(__file__).resolve().parents[4] / "src/sites/jazz/data/eras.json").read_text(encoding="utf-8")
)


def test_single_range():
    assert assign_era(1975, [], ERAS) == "fusion"


def test_overlap_resolved_by_style():
    assert assign_era(1958, ["Free Jazz"], ERAS) == "free-jazz"
    assert assign_era(1958, ["Hard Bop"], ERAS) == "hard-bop"


def test_overlap_without_style_takes_latest_start():
    assert assign_era(1958, [], ERAS) == "free-jazz"


def test_style_outside_year_range_is_ignored():
    assert assign_era(1975, ["Bop"], ERAS) == "fusion"


def test_after_last_range_is_last_era():
    assert assign_era(2026, [], ERAS) == "contemporary"


def test_before_first_range_is_first_era():
    assert assign_era(1895, [], ERAS) == "early-jazz"


def test_every_result_is_a_known_id():
    ids = {e["id"] for e in ERAS}
    for year in range(1890, 2031):
        assert assign_era(year, [], ERAS) in ids
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_era.py -q`
Expected: FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Implement**

```python
STYLE_ERA = {
    "Dixieland": "early-jazz",
    "Ragtime": "early-jazz",
    "Swing": "swing",
    "Big Band": "swing",
    "Bop": "bebop",
    "Cool Jazz": "cool-jazz",
    "Hard Bop": "hard-bop",
    "Soul-Jazz": "hard-bop",
    "Free Jazz": "free-jazz",
    "Avant-garde Jazz": "free-jazz",
    "Free Improvisation": "free-jazz",
    "Fusion": "fusion",
    "Jazz-Funk": "fusion",
    "Jazz-Rock": "fusion",
}


def assign_era(year: int, styles: list[str], eras: list[dict]) -> str:
    first = min(eras, key=lambda e: e["years"][0])
    last = max(eras, key=lambda e: e["years"][1])
    if year < first["years"][0]:
        return first["id"]
    if year > last["years"][1]:
        return last["id"]
    containing = [e for e in eras if e["years"][0] <= year <= e["years"][1]]
    if not containing:
        return max((e for e in eras if e["years"][1] < year), key=lambda e: e["years"][1])["id"]
    ids = {e["id"] for e in containing}
    for style in styles:
        era = STYLE_ERA.get(style)
        if era in ids:
            return era
    return max(containing, key=lambda e: e["years"][0])["id"]
```

- [ ] **Step 4: Run to verify pass**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_era.py -q`
Expected: `7 passed`

- [ ] **Step 5: Commit, then checkpoint Part A**

```bash
git add scripts/gems/jazz/era.py scripts/gems/jazz/tests/test_era.py
git commit -m "feat(gems): era assignment for jazz picks"
```

Update progress.md (lead counts per source, merged count, any gaps) and invoke the `checkpointing` skill for the Part A → Part B handoff.

---

## Part B — Shared harvest and scoring with a site parameter

**Gate:** the Fatback session has committed its Phase 2 (harvest + score) on `main`. Check with `git log main --oneline -- scripts/gems/score.py`. Until then, stop after Part A.

### Task B1: Site parameter for `harvest.py` and `score.py`

**Files:**
- Create: `scripts/gems/sites.py`
- Modify: `scripts/gems/harvest.py`, `scripts/gems/score.py`
- Test: `scripts/gems/jazz/tests/test_sites.py`

**Interfaces:**
- Consumes: Fatback's committed `harvest.py` (`STYLES`, `LABELS`, `OUT`, `entry_from_search`, `resolve_master`, `merge`, `main`) and `score.py` (`CATALOG`, `CACHE`, `main`); `leads.OUT` from Task A1.
- Produces: `Site` (`id`, `catalog: Path`, `cache: Path`, `styles: tuple[str, ...]`, `labels: tuple[str, ...]`, `genre: str | None`, `leads: Path | None`); `SITES: dict[str, Site]`; `harvest.main(site_id: str = "funk")`; `score.main(site_id: str = "funk")`; both CLIs accept `--site` (default `funk`, so Fatback's commands and output paths are unchanged).

- [ ] **Step 1: Rebase and compare**

```bash
git fetch . main:main 2>/dev/null || true
git rebase main
git hash-object scripts/gems/harvest.py scripts/gems/score.py
```

If either hash differs from the plan-time hashes in Task 0, read the committed file in full and adapt Steps 3–4 to its actual names; record each adaptation in progress.md before editing.

- [ ] **Step 2: Write the failing tests**

```python
from scripts.gems import harvest
from scripts.gems.sites import SITES


def test_funk_site_reproduces_current_constants():
    funk = SITES["funk"]
    assert funk.styles == tuple(harvest.STYLES)
    assert funk.labels == tuple(harvest.LABELS)
    assert funk.cache == harvest.OUT.parent
    assert funk.genre is None and funk.leads is None


def test_jazz_site_is_separate():
    jazz = SITES["jazz"]
    assert jazz.cache.name == "jazz"
    assert jazz.genre == "Jazz"
    assert "Strata-East" in jazz.labels and "BBE" in jazz.labels
    assert jazz.catalog.parts[-3:] == ("jazz", "data", "albums.json")


def test_jazz_genre_filter():
    assert harvest.passes_genre({"genres": ["Jazz", "Funk / Soul"]}, "Jazz")
    assert not harvest.passes_genre({"genres": ["Funk / Soul"]}, "Jazz")
    assert harvest.passes_genre({"genres": []}, None)
```

- [ ] **Step 3: Implement `sites.py`**

```python
from dataclasses import dataclass
from pathlib import Path

from scripts.recs import common

GEMS = Path(__file__).resolve().parent

FUNK_STYLES = (
    "Funk", "Afrobeat", "Soul-Jazz", "Jazz-Funk", "Boogaloo", "Samba Soul", "Bayou Funk", "P.Funk",
)
FUNK_LABELS = (
    "Numero Group", "Now-Again Records", "Analog Africa", "Soundway", "Strut", "Jazzman",
    "Tramp Records", "Mr Bongo", "BBE", "Be With Records", "Luv N' Haight", "Soul Jazz Records",
    "Far Out Recordings", "Light In The Attic", "Habibi Funk Records", "Vampisoul",
)
JAZZ_STYLES = (
    "Hard Bop", "Post Bop", "Modal", "Free Jazz", "Avant-garde Jazz", "Soul-Jazz", "Cool Jazz",
    "Bop", "Fusion", "Contemporary Jazz", "Latin Jazz", "Free Improvisation", "Big Band",
)
JAZZ_LABELS = (
    "Strata-East", "Black Jazz Records", "Tribe", "India Navigation", "Three Blind Mice", "MPS Records",
    "Muse Records", "Enja", "BYG Records", "SteepleChase", "Blue Note", "Prestige", "Riverside",
    "Impulse!", "ECM Records", "Criss Cross Jazz",
)
JAZZ_REISSUE_LABELS = ("BBE", "Mr Bongo", "Wewantsounds", "Jazz Is Dead", "Strut")


@dataclass(frozen=True)
class Site:
    id: str
    catalog: Path
    cache: Path
    styles: tuple[str, ...]
    labels: tuple[str, ...]
    genre: str | None
    leads: Path | None


SITES = {
    "funk": Site(
        "funk", common.ROOT / "src/sites/funk/data/albums.json", GEMS / "cache",
        FUNK_STYLES, FUNK_LABELS, None, None,
    ),
    "jazz": Site(
        "jazz", common.ROOT / "src/sites/jazz/data/albums.json", GEMS / "cache" / "jazz",
        JAZZ_STYLES, JAZZ_LABELS + JAZZ_REISSUE_LABELS, "Jazz", GEMS / "cache" / "jazz" / "leads.json",
    ),
}
```

Blue Note Tone Poet is a series inside the Blue Note label, not its own Discogs label; Blue Note is already in `JAZZ_LABELS`, so Tone Poet originals arrive through it. Each label's matched Discogs entity is printed by the harvest before its sweep (existing behaviour); a label printing `NO EXACT MATCH` is logged in progress.md and its name corrected only to an entity name verified on discogs.com.

- [ ] **Step 4: Parameterize `harvest.py` and `score.py`**

In `harvest.py`: replace the `STYLES`/`LABELS` literals with `from scripts.gems.sites import FUNK_LABELS as LABELS, FUNK_STYLES as STYLES, SITES` (names kept so the funk test and any Fatback import still resolve); add

```python
def passes_genre(entry: dict, genre: str | None) -> bool:
    return genre is None or genre in (entry.get("genres") or [])
```

and change `main()` to `main(site_id: str = "funk")`, reading `site = SITES[site_id]`, iterating `site.styles` and `site.labels`, writing to `site.cache / "candidates.json"`, dropping entries where `not passes_genre(e, site.genre)` before `merge`, and, when `site.leads` exists, resolving each lead with `resolve_master(lead["artist"], lead["title"], f"lead:{ev_source}")` (first evidence source), copying `lead["evidence"]` onto the entry (`entry.setdefault("evidence", []).extend(...)`), applying `OWNER_FLOOR` and `passes_genre`, and merging. In `merge`, also union `evidence` lists (dedupe on `(source, url)`), so one master never yields two candidates. Add `argparse` `--site` (choices `funk`, `jazz`, default `funk`) under `if __name__ == "__main__":`.

In `score.py`: `main(site_id)` reads `SITES[site_id].catalog` instead of `CATALOG` and `SITES[site_id].cache` instead of `CACHE`; `--site` flag as above.

Add to `test_sites.py`:

```python
def test_merge_unions_evidence():
    pool = {}
    a = {"master_id": 1, "sources": ["style:Hard Bop"], "evidence": [{"source": "sideman", "url": "u1", "note": ""}]}
    b = {"master_id": 1, "sources": ["label:BBE"], "evidence": [{"source": "sideman", "url": "u1", "note": ""}, {"source": "bandcamp_daily", "url": "u2", "note": ""}]}
    harvest.merge(pool, [a])
    harvest.merge(pool, [b])
    assert len(pool) == 1
    assert sorted(e["url"] for e in pool[1]["evidence"]) == ["u1", "u2"]
    assert pool[1]["sources"] == ["label:BBE", "style:Hard Bop"]
```

- [ ] **Step 5: Run tests and the funk regression**

Run: `python3 -m pytest scripts/gems/jazz/tests scripts/recs/tests -q` → all pass.
Run: `python3 -m scripts.gems.harvest --site funk` → must hit cache only (`api_calls` 0) and write a `candidates.json` identical to the one Fatback committed/produced: `python3 -c "import json;a=json.load(open('scripts/gems/cache/candidates.json'));print(len(a))"` matches the count in the Fatback progress log.

- [ ] **Step 6: Commit**

```bash
git add scripts/gems/sites.py scripts/gems/harvest.py scripts/gems/score.py scripts/gems/jazz/tests/test_sites.py
git commit -m "feat(gems): site parameter for harvest and score"
```

### Task B2: Jazz harvest run

**Files:** none changed; output `scripts/gems/cache/jazz/candidates.json`.

- [ ] **Step 1:** Confirm `scripts/gems/cache/jazz/leads.json` exists (Task A4 step 5).
- [ ] **Step 2:** Run in the background: `python3 -m scripts.gems.harvest --site jazz` (hours cold).
- [ ] **Step 3:** Log in progress.md: per-style counts (a style with 0 results is a wrong Discogs style name; remove it and note it), each label's matched entity, lead resolution counts, total candidates, by-source counts.
- [ ] **Step 4:** Commit only code changes if Step 3 required any (style list fixes): `git commit -m "fix(gems): jazz style list per Discogs harvest"`.

### Task B3: Jazz calibration and scoring

**Files:** none changed; outputs `scripts/gems/cache/jazz/anchors.json`, `scored.json`.

- [ ] **Step 1:** Run in the background: `python3 -m scripts.gems.score --site jazz` (1000 canon resolutions, ~40 min cold).
- [ ] **Step 2:** Log: canon resolved count, owner distribution (min, p10, median, max), fixed cutoff, share of canon under it (must be ≤ 10%, success criterion 2), band size, passing-rating count.
- [ ] **Step 3: Yield check.** If the passing-rating count is under 300 (Spotify removes a quarter to a third, and the cap removes more), stop and report to Joseph with the numbers; do not relax the definition in this session. The jazz canon is 1000 albums and broader than Fatback's 200, so its 10th-percentile owner count, and therefore the cutoff, may be low.
- [ ] **Step 4:** Checkpoint Part B (progress.md + `checkpointing` skill).

---

## Part C — Spotify, shortlist, verification, writing

**Gate:** the Fatback session has committed its Spotify check (stage 3), shortlist (stage 4), and verification (stage 5) code. Rebase `feat/jazz-gems` onto `main`, then read those modules in full and record their entry points and output schemas in progress.md before Task C1.

### Task C1: Spotify TW check for jazz

- [ ] **Step 1:** Apply the same `--site` parameterization pattern as Task B1 to the Spotify stage (input `site.cache / "scored.json"`, output `site.cache / "spotify.json"`), with a funk cache-only regression run proving identical output.
- [ ] **Step 2:** Run `--site jazz` on candidates passing the rating gate.
- [ ] **Step 3:** Log matched / rejected counts and rejection reasons.
- [ ] **Step 4:** Commit `feat(gems): site parameter for Spotify check`.

### Task C2: Jazz shortlist with ownership filter and taste order

**Files:**
- Create: `scripts/gems/jazz/shortlist.py`
- Test: `scripts/gems/jazz/tests/test_shortlist.py`

**Interfaces:**
- Consumes: `site.cache / "spotify.json"` entries (scored candidate fields plus the Spotify stage's direct album URL field, name recorded at the Part C gate), `order_picks` (Task A5), taste profile `owned.norm_keys` and `owned.spotify_album_ids`.
- Produces: `not_owned(c: dict, owned_keys: set[str], owned_ids: set[str], url_field: str) -> bool`; `shortlist(cands: list[dict], ctx, owned_keys, owned_ids, url_field, limit: int = 300) -> list[dict]`; file `scripts/gems/out/jazz/shortlist.json`; printed checks for success criteria 1 and 3.

- [ ] **Step 1: Write the failing tests**

```python
from scripts.gems.jazz.shortlist import not_owned, shortlist
from scripts.recs.build_recommendations import build_context

CTX = build_context({"artists": [], "labels": [], "styles": []}, {"similar": {}, "artist_tags": {}}, {}, {})


def _c(artist, title, url, have=900, formats=("LP", "Album"), genres=("Jazz",)):
    return {"artist": artist, "title": title, "spotify": url, "have": have, "formats": list(formats), "genres": list(genres), "labels": [], "credits": []}


def test_owned_by_key_or_spotify_id_is_dropped():
    c = _c("Grant Green", "Idle Moments", "https://open.spotify.com/album/AAAAAAAAAAAAAAAAAAAAAA")
    assert not not_owned(c, {"grant green::idle moments"}, set(), "spotify")
    assert not not_owned(c, set(), {"AAAAAAAAAAAAAAAAAAAAAA"}, "spotify")
    assert not_owned(c, set(), set(), "spotify")


def test_shortlist_requires_direct_album_url():
    good = _c("A", "X", "https://open.spotify.com/album/BBBBBBBBBBBBBBBBBBBBBB")
    search = _c("B", "Y", "https://open.spotify.com/search/B%20Y")
    out = shortlist([good, search], CTX, set(), set(), "spotify")
    assert [c["artist"] for c in out] == ["A"]


def test_shortlist_rejects_non_album_and_non_jazz():
    single = _c("A", "X", "https://open.spotify.com/album/CCCCCCCCCCCCCCCCCCCCCC", formats=("Single",))
    funk = _c("B", "Y", "https://open.spotify.com/album/DDDDDDDDDDDDDDDDDDDDDD", genres=("Funk / Soul",))
    assert shortlist([single, funk], CTX, set(), set(), "spotify") == []
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_shortlist.py -q` → FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Implement**

```python
import re
from collections import Counter
from pathlib import Path

from scripts.gems.jazz.order import order_picks
from scripts.gems.sites import SITES
from scripts.recs import common
from scripts.recs.build_recommendations import build_context

ALBUM_URL = re.compile(r"^https://open\.spotify\.com/album/[A-Za-z0-9]{22}$")
NON_ALBUM = {"Single", "EP", "Comp", "Compilation", "Promo", "Smplr"}
OUT = Path(__file__).resolve().parent.parent / "out" / "jazz" / "shortlist.json"


def not_owned(c: dict, owned_keys: set[str], owned_ids: set[str], url_field: str) -> bool:
    if common.norm_key(c["artist"], c["title"]) in owned_keys:
        return False
    return common.spotify_album_id(c.get(url_field) or "") not in owned_ids


def _eligible(c: dict, owned_keys: set[str], owned_ids: set[str], url_field: str) -> bool:
    if not ALBUM_URL.match(c.get(url_field) or ""):
        return False
    if NON_ALBUM & set(c.get("formats") or []):
        return False
    if "Jazz" not in (c.get("genres") or []):
        return False
    return not_owned(c, owned_keys, owned_ids, url_field)


def shortlist(cands, ctx, owned_keys, owned_ids, url_field, limit=300):
    pool = [c for c in cands if _eligible(c, owned_keys, owned_ids, url_field)]
    return order_picks(pool, ctx)[:limit]
```

`main()` (url field name and input path from the Part C gate notes): loads `spotify.json`, the taste profile, and `scripts/recs/cache/lastfm.json`; builds `ctx = build_context(profile, lastfm, {}, {})`; writes `OUT`; prints count, distinct `cap_key` artists, max per artist, and any entry whose formats intersect `NON_ALBUM` or whose genres lack `Jazz` (must be 0).

- [ ] **Step 4: Run tests, then live run**

Run: `python3 -m pytest scripts/gems/jazz/tests/test_shortlist.py -q` → `3 passed`
Run: `python3 -m scripts.gems.jazz.shortlist` → log counts. Criteria 1 (≥ 200 from ≥ 80 artists, ≤ 3 each) and 3 (zero non-album/non-jazz) are read off this output; if criterion 1 fails, report to Joseph.

- [ ] **Step 5: Commit** `feat(gems): jazz shortlist with ownership filter and taste order`

### Task C3: Per-album verification

- [ ] **Step 1:** Run the Fatback verification stage on `out/jazz/shortlist.json` with its documented batch size (about 25 per Sonnet worker), output `scripts/gems/out/jazz/facts/*.json`. Each facts file must carry the Discogs release URL and ≥ 1 written source URL; workers are instructed to WRITE files and not plan.
- [ ] **Step 2:** Verify by file check: count facts files equals shortlist count; list any missing or with zero written sources; those albums are dropped from the pick set and listed in progress.md.
- [ ] **Step 3:** Run the second independent re-check pass the Fatback stage defines; log disagreements and their resolution.

### Task C4: Write picks into the jazz pack

**Files:**
- Create: `scripts/gems/jazz/write_pack.py`
- Modify (generated): `src/sites/jazz/data/albums.json`, `src/sites/jazz/data/albumsDetail.json`

**Interfaces:**
- Consumes: facts files (Task C3), `assign_era` (Task A6), the shared `tier` / `anchors` field contract from the Fatback data model (read at the Part C gate).
- Produces: every canon album gets `tier: "anchor"`; each verified pick appended with `id` (`common.slugify(f"{title}-{artist}")`, suffixed `-2` on collision), `title`, `artist`, `artistId` (`common.slugify(artist)`), `year`, `label`, `era` (`assign_era`), `genres` (Discogs styles lower-cased), `albumDNA`, `coverUrl` (filled by Task C5), `spotifyUrl` (direct), `tier: "pick"`, optional `anchors`; detail fields (reasons with source URLs, Discogs URL) in `albumsDetail.json` per the existing split.

- [ ] **Step 1:** Write `albumDNA` for every pick in the main loop, from its facts file only (label, year, personnel, source reasons). No claim the facts file does not support. Store drafts in `scripts/gems/out/jazz/dna.json` (`{pick_id: text}`). In the same pass, write `anchors` (1–2 `{id, note}`) only where the facts file documents a connection to a canon album id (shared player, same producer, same label session); picks without one get no `anchors` field. Every anchor id must exist in `albums.json` with `tier: "anchor"`.
- [ ] **Step 2:** Implement `write_pack.py` to merge facts + `dna.json` into the two JSON files as specified above, never touching canon fields other than adding `tier`.
- [ ] **Step 3:** Run `node scripts/validate_site_pack.mjs jazz` → exit 0 (every pick has a known era and all required fields).
- [ ] **Step 4:** Commit `feat(jazz): add verified gem picks to the jazz pack`.

### Task C5: Covers and links

- [ ] **Step 1:** Run the existing cover pipeline for the jazz site (`scripts/resolve_cover_urls.py`, `scripts/fetch_covers.py --site jazz`) on picks; covers land in `src/sites/jazz/public/covers/*.webp` and `coverManifest.json`.
- [ ] **Step 2:** Print picks without a cover entry; each is either resolved by hand from a verified source or dropped and logged. Criterion 4 requires zero missing.
- [ ] **Step 3:** Commit `feat(jazz): covers for gem picks`.

### Task C6: Hand spot-check

- [ ] **Step 1:** Pick 30 random picks with a fixed seed (`random.Random(1972).sample`), and for each open its Discogs release page and compare title, artist, year, label, rating, owners.
- [ ] **Step 2:** Log a table of the 30 with match/mismatch per field in progress.md (criterion 5). Any mismatch: fix the data from the Discogs page, then re-sample 10 more.
- [ ] **Step 3:** Checkpoint Part C (progress.md + `checkpointing` skill).

---

## Part D — Site changes

**Gate:** the Fatback session has committed its Phase 6 site changes (`referencePages` flag, `tier` on `Album`, picks-only Home, anchors block). Rebase onto `main`; read `src/App.tsx`, `src/types/site.ts`, `src/types/index.ts`, `src/components/layout/Header.tsx`, `src/pages/Albums.tsx`, `src/pages/Album.tsx`, and `src/pages/Home.tsx` in full; the code below targets the plan-time shapes and must be adapted to the committed ones, keeping Fatback's names.

### Task D1: `paths` and `anchorsBrowsable` flags

**Files:**
- Modify: `src/types/site.ts` (`SiteFeatures`), `src/sites/funk/config.ts`, `src/sites/jazz/config.ts`, `src/App.tsx`, `src/components/layout/Header.tsx`

- [ ] **Step 1:** Add to `SiteFeatures`:

```ts
  paths: boolean;
  anchorsBrowsable: boolean;
```

- [ ] **Step 2:** Funk config: `paths: true, anchorsBrowsable: false` (reproduces Fatback's spec). Jazz config: `referencePages: false, connections: false, historicalEvents: false, paths: false, anchorsBrowsable: true`, `discover` unchanged.
- [ ] **Step 3:** `App.tsx`: wrap the two Paths routes the same way the `connections` route is wrapped:

```tsx
              {siteConfig.features.paths && <Route path="/paths" element={<Paths />} />}
              {siteConfig.features.paths && <Route path="/path/:id" element={<Path />} />}
```

- [ ] **Step 4:** `Header.tsx`: give the Paths nav item the same gating mechanism the committed Header uses for `referencePages` items (or `enabled: siteConfig.features.paths` if it uses the Explore-items pattern).
- [ ] **Step 5:** `grep -rn "'/paths'\|\"/paths\"\|/path/" src --include=*.tsx` and gate every remaining link to Paths on `siteConfig.features.paths`.
- [ ] **Step 6:** `npm run typecheck && npm run lint` → pass. Commit `feat(site): paths and anchorsBrowsable feature flags`.

### Task D2: Picks / All toggle on the Albums page

**Files:**
- Modify: `src/pages/Albums.tsx`

- [ ] **Step 1:** Add state initialised from the URL, next to the other filters:

```tsx
  const [showAll, setShowAll] = useState(searchParams.get('show') === 'all');
```

- [ ] **Step 2:** Choose the pool before every other filter inside `filteredAlbums`:

```tsx
    const pool =
      siteConfig.features.anchorsBrowsable && showAll
        ? albums
        : albums.filter((album) => album.tier === 'pick');
    let result = pool;
```

and add `showAll` to that `useMemo` dependency list.

- [ ] **Step 3:** Render the toggle above the era chips only when `siteConfig.features.anchorsBrowsable`:

```tsx
        {siteConfig.features.anchorsBrowsable && (
          <div className="flex gap-2 mb-4" role="group" aria-label="Album set">
            {[
              { value: false, label: 'Picks' },
              { value: true, label: 'All' },
            ].map((opt) => (
              <button
                key={opt.label}
                type="button"
                aria-pressed={showAll === opt.value}
                onClick={() => {
                  setShowAll(opt.value);
                  updateFilter('show', opt.value ? 'all' : null);
                }}
                className={`px-3 py-1 rounded-full border text-sm transition-colors ${
                  showAll === opt.value
                    ? 'bg-charcoal text-cream border-charcoal'
                    : 'border-border text-warm-gray hover:text-charcoal'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        )}
```

Use the class names the existing era chips use if these differ, and confirm `updateFilter` resets pagination the way the other filters do.

- [ ] **Step 4:** Empty state: with Picks selected and a search that matches only canon albums, the existing "no albums match" state must render (not a blank grid).
- [ ] **Step 5:** `npm run typecheck && npm run lint` → pass. Commit `feat(albums): picks/all toggle`.

### Task D3: Jazz copy and sitemap

**Files:**
- Modify: `src/sites/jazz/config.ts`, `src/sites/jazz/public/sitemap.xml`

- [ ] **Step 1:** Copy (main loop). Count picks: `python3 -c "import json;print(sum(a.get('tier')=='pick' for a in json.load(open('src/sites/jazz/data/albums.json'))))"`. Set:
  - `tagline: 'Hidden Gems in Jazz'`
  - `seoDescription: 'Jazz albums worth finding: highly rated, little known, drawn from collector labels, reissue crates, and the players on records you already love.'`
  - `copy.homeTitle: 'Jazz Worth Finding'`
  - `copy.homeDescription: '<count> jazz albums with strong ratings and small followings.'` with the printed count
  - `copy.albumsPageTitle: 'Jazz Gems'`
  - `copy.albumsDescriptionSuffix: 'jazz albums worth finding.'`
  Any other `copy` field that names eras, artists, paths, or "1000" is rewritten to match.
- [ ] **Step 2:** Sitemap: remove every `<url>` whose `<loc>` contains `#/era`, `#/eras`, `#/artist`, `#/artists`, `#/timeline`, `#/influence`, `#/context`, `#/path`, `#/paths`:

```bash
python3 - <<'EOF'
import re
p = "src/sites/jazz/public/sitemap.xml"
s = open(p, encoding="utf-8").read()
dead = re.compile(r"#/(eras?|artists?|timeline|influence|context|paths?)\b")
s = re.sub(r"\s*<url>.*?</url>", lambda m: "" if dead.search(m.group(0)) else m.group(0), s, flags=re.S)
open(p, "w", encoding="utf-8").write(s)
EOF
grep -c "<url>" src/sites/jazz/public/sitemap.xml
```

- [ ] **Step 3:** Commit `feat(jazz): recommendation copy and sitemap`.

### Task D4: Jazz shelves from picks

**Files:**
- Create: `scripts/gems/jazz/shelves.json`
- Modify (generated): `src/sites/jazz/data/recommendations.json`, `recCoverManifest.json`

- [ ] **Step 1:** Define shelves using the matcher format of the committed Fatback shelf builder (read at the gate): label/scene shelves (Strata-East and the artist-run labels: Strata-East, Black Jazz Records, Tribe, India Navigation; Japan: Three Blind Mice and other Japanese labels in picks; Europe: MPS Records, Enja, SteepleChase, BYG Records; Muse Records), an evidence shelf for `sideman`, one for reissue-label sources (`label:BBE`, `label:Mr Bongo`, `label:Wewantsounds`, `label:Jazz Is Dead`, `label:Strut`), one for `bandcamp_daily`.
- [ ] **Step 2:** Run the shared builder for jazz. Shelves under 5 picks are dropped by the builder and listed in the run output.
- [ ] **Step 3:** Write each surviving shelf's title and blurb in the main loop from its actual contents.
- [ ] **Step 4:** Commit `feat(jazz): gem shelves`.

### Task D5: Validator checks for jazz picks

**Files:**
- Modify: `scripts/validate_site_pack.mjs`

- [ ] **Step 1:** If the committed validator already enforces these for every `tier: "pick"` album, skip to Step 3; add only what is missing:

```js
const SPOTIFY_ALBUM = /^https:\/\/open\.spotify\.com\/album\/[A-Za-z0-9]{22}$/;
if (Array.isArray(albums)) {
  const covers = parsed['coverManifest.json'] ?? load('coverManifest.json') ?? {};
  for (const a of albums) {
    if (a.tier !== 'pick') continue;
    if (!SPOTIFY_ALBUM.test(a.spotifyUrl ?? '')) {
      console.error(`albums.json (${a.id}): pick without a direct Spotify album URL`);
      failed = true;
    }
    if (!(a.id in covers)) {
      console.error(`albums.json (${a.id}): pick without a cover manifest entry`);
      failed = true;
    }
  }
}
```

Discogs URL and written-source checks run against `albumsDetail.json` using the field names the Fatback data model committed.
- [ ] **Step 2:** Break one pick on purpose (blank its `spotifyUrl` in a scratch copy run via `node scripts/validate_site_pack.mjs jazz` after temporarily editing), confirm exit 1, restore.
- [ ] **Step 3:** `npm run build:jazz && npm run build:funk` → both pass. Commit `feat(validate): pick checks for streaming link and cover`.

### Task D6: Verification and deploy

- [ ] **Step 1:** `npm run typecheck && npm run lint && npm run build:jazz && npm run build:funk && python3 -m pytest scripts/gems/jazz/tests scripts/recs/tests -q` → all pass.
- [ ] **Step 2:** `npm run dev:jazz`; in a fresh browser context (chrome-devtools-mcp), Home: hero, Today's Pick, random picker, and every shelf show only picks (check three ids each against `tier` in `albums.json`); nav shows Home and Albums only.
- [ ] **Step 3 (Review Focus 1):** Open a pick whose `artistId` is absent from `artists.json`; album page renders with the artist name as plain text, no console error; the same album appears correctly in search and in a card.
- [ ] **Step 4 (Review Focus 3):** Visit `/#/artist/miles-davis`, `/#/era/bebop`, `/#/paths`, `/#/influence`, `/#/timeline`; each shows the 404 page with working nav.
- [ ] **Step 5 (Review Focus 4):** Albums: default Picks; switch to All, add `?era=hard-bop&q=blue`, reload, copy the URL into a new tab; state persists and the count changes between Picks and All.
- [ ] **Step 6:** A canon album page renders. A pick page shows its reasons with working source links.
- [ ] **Step 7: Fatback regression:** `npm run dev:funk`; Fatback's pages as its own spec defines them (Paths present, no picks/all toggle) are unchanged by this branch.
- [ ] **Step 8:** Merge: `git checkout main && git merge --ff-only feat/jazz-gems` (rebase first if main moved), run Step 1 again on main.
- [ ] **Step 9:** `npm run deploy:jazz`; repeat Steps 2 and 4 on https://smack-cats-jazz.web.app. Approving this plan approves this deploy once Steps 1–7 pass.
- [ ] **Step 10:** Log results in progress.md, remove the worktree (`git worktree remove ../jazz_albums_recommends-jazz-gems`), update CLAUDE.md's Smack Cats description and content stats, final checkpoint.
