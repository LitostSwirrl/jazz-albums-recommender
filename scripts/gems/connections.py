"""Fatback gems stage 6 prep: find sourced links between candidate picks and
the 200 anchors, from Discogs credits. A link is a person (Discogs artist id)
credited on both main releases, as main artist, release-level credit or
track-level credit. Each link carries both release URLs as its source.

Consumes the site's out/round2.json (or another list via --list) and cache/anchors.json.
Produces the site's out/connections.json:
  {pick master_id: [{anchor, person, pick_roles, anchor_roles, pick_release, anchor_release}]}
Run: python3 -m scripts.gems.connections [--site funk|jazz] [--list round2.json]
"""

import argparse
from collections import defaultdict

import requests

from scripts.gems.harvest import API, _get
from scripts.gems.sites import SITES
from scripts.recs import common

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


def main(site_id: str = "funk", list_name: str = "round2.json") -> None:
    site = SITES[site_id]
    common.load_env()
    anchors = [a for a in common.load_json(site.cache / "anchors.json")["anchors"] if a.get("master_id")]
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
    args = parser.parse_args()
    main(args.site, args.list)
