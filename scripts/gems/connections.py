"""Fatback gems stage 6 prep: find sourced links between candidate picks and
the 200 anchors, from Discogs credits. A link is a person (Discogs artist id)
credited on both main releases, as main artist, release-level credit or
track-level credit. Each link carries both release URLs as its source.

Consumes the site's out/round2.json (or another list via --list) and cache/anchors.json.
Produces the site's out/connections.json:
  {pick master_id: [{anchor, person, pick_roles, anchor_roles, pick_release, anchor_release}]}
With --verified-anchors an anchor is used only if its Discogs match was exact and
the cached master's title and one of its artists match the canon album; the
dropped anchors are printed and written to the site's out/anchors_dropped.json.
Run: python3 -m scripts.gems.connections [--site funk|jazz] [--list round2.json] [--verified-anchors]
"""

import argparse
from collections import defaultdict
from unittest import mock

import requests

from scripts.gems.harvest import API, _get
from scripts.gems.sites import SITES
from scripts.recs import common
from scripts.recs.fetch_discogs import clean_discogs_name

SKIP_ROLES = ("Mastered", "Lacquer", "Design", "Photography", "Artwork", "Liner Notes", "Remastered", "Layout", "Art Direction", "Engineer", "Recorded By", "Mixed By", "Mastering", "Cutting", "Supervised By", "Coordinator", "Management", "Executive")


def people(master_id: int) -> tuple[int | None, dict[int, dict]]:
    try:
        master = _get(f"{API}/masters/{master_id}")
        release = _get(f"{API}/releases/{master['main_release']}")
    except (requests.RequestException, KeyError):
        return None, {}
    found: dict[int, dict] = {}

    def add(person: dict, role: str) -> None:
        if not person.get("id") or any(s in role for s in SKIP_ROLES):
            return
        entry = found.setdefault(person["id"], {"name": person.get("name"), "roles": set()})
        entry["roles"].add(role)

    for a in release.get("artists", []):
        add(a, "Main artist")
    for c in release.get("extraartists", []):
        add(c, c.get("role") or "")
    for track in release.get("tracklist", []):
        for c in track.get("extraartists", []):
            add(c, c.get("role") or "")
    return master["main_release"], found


def cached_master(master_id: int) -> dict:
    def refuse(*args, **kwargs):
        raise LookupError(f"master {master_id} is not in the Discogs cache")

    with mock.patch.object(requests, "get", refuse):
        return _get(f"{API}/masters/{master_id}")


def contains_either_way(a: str, b: str) -> bool:
    return bool(a) and bool(b) and (a in b or b in a)


def anchor_matches_canon(canon: dict, master: dict) -> bool:
    if not contains_either_way(common.norm(clean_discogs_name(master.get("title", ""))), common.norm(canon["title"])):
        return False
    wanted = common.norm(canon["artist"])
    return any(
        contains_either_way(common.norm(clean_discogs_name(a.get("name", ""))), wanted)
        for a in master.get("artists", [])
    )


def verify_anchors(anchors: list[dict], catalog: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    kept, dropped = [], []
    for a in anchors:
        canon = catalog[a["id"]]
        master = cached_master(a["master_id"])
        if a.get("exact") and anchor_matches_canon(canon, master):
            kept.append(a)
            continue
        dropped.append(
            {
                "id": a["id"],
                "master_id": a["master_id"],
                "exact": bool(a.get("exact")),
                "canon_artist": canon["artist"],
                "canon_title": canon["title"],
                "discogs_artist": ", ".join(clean_discogs_name(x.get("name", "")) for x in master.get("artists", [])),
                "discogs_title": master.get("title", ""),
            }
        )
    return kept, dropped


def main(site_id: str = "funk", list_name: str = "round2.json", verified_anchors: bool = False) -> None:
    site = SITES[site_id]
    common.load_env()
    anchors = [a for a in common.load_json(site.cache / "anchors.json")["anchors"] if a.get("master_id")]
    if verified_anchors:
        catalog = {a["id"]: a for a in common.load_json(site.catalog)}
        anchors, dropped = verify_anchors(anchors, catalog)
        common.save_json(site.out / "anchors_dropped.json", dropped)
        for d in dropped:
            print(
                f"  dropped {d['id']} (exact={d['exact']}): canon {d['canon_artist']} - {d['canon_title']}"
                f" | Discogs {d['discogs_artist']} - {d['discogs_title']}"
            )
        print(f"{len(dropped)} anchors dropped, {len(anchors)} kept")
    by_person: dict[int, list[dict]] = defaultdict(list)
    for i, a in enumerate(anchors, 1):
        release, found = people(a["master_id"])
        for pid, p in found.items():
            by_person[pid].append({"anchor": a["id"], "release": release, "roles": sorted(p["roles"])})
        if i % 50 == 0:
            print(f"  anchors {i}/{len(anchors)}")

    links = {}
    pool = common.load_json(site.out / list_name)
    for c in pool:
        release, found = people(c["master_id"])
        hits = [
            {
                "anchor": hit["anchor"],
                "person": p["name"],
                "pick_roles": sorted(p["roles"]),
                "anchor_roles": hit["roles"],
                "pick_release": f"https://www.discogs.com/release/{release}",
                "anchor_release": f"https://www.discogs.com/release/{hit['release']}",
            }
            for pid, p in found.items()
            for hit in by_person.get(pid, [])
        ]
        if hits:
            links[str(c["master_id"])] = hits
    common.save_json(site.out / "connections.json", links)
    print(f"{len(pool)} candidates, {len(links)} with at least one shared person; anchors with credits {len(anchors)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    parser.add_argument("--list", default="round2.json", help="candidate pool under the site's out/")
    parser.add_argument("--verified-anchors", action="store_true", help="use only anchors whose Discogs master matches the canon album")
    args = parser.parse_args()
    main(args.site, args.list, args.verified_anchors)
