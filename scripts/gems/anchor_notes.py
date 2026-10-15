"""Fatback gems stage 6: pick 1-2 anchors per pick from the shared-person
links and write each as one sentence built only from the Discogs credits.
Songwriting and non-musical credits (A&R, cover, creative director, reissue
producer, compiled by, liner notes) are ignored: they link covers and
reissues, not shared sessions.
Ranking: more shared people with the same anchor first, then a main-artist
link, then performers over producers and arrangers.

Consumes the site's out/picks.json, out/connections.json and its
src/sites/<site>/data/albums.json.
Produces the site's out/anchor_notes.json:
  {pick master_id: [{id, note, sources: [pick release, anchor release]}]}
Run: python3 -m scripts.gems.anchor_notes [--site funk|jazz]
"""

import argparse
import re
from collections import defaultdict

from scripts.gems.sites import SITES
from scripts.recs import common

IGNORED = (
    "Written",
    "Composed",
    "Lyrics",
    "Music By",
    "Words By",
    "Songwriter",
    "A&R",
    "Cover",
    "Creative Director",
    "Reissue Producer",
    "Compiled By",
    "Liner Notes",
)
MAX_ANCHORS = 2


def role(roles: list[str]) -> str | None:
    kept = [r for r in roles if r and not any(w in r for w in IGNORED)]
    if not kept:
        return None
    if "Main artist" in kept:
        return "Main artist"
    text = re.sub(r"\s*\[.*?\]", "", kept[0]).split(",")[0].strip()
    return (
        text.lower()
        if text not in {"Producer", "Arranged By", "Conductor", "Programmed By"}
        else text.lower().replace(" by", "")
    )


CREDITED = {"producer": "producer", "arranged": "arranger", "conductor": "conductor"}


def phrase(role: str, here: bool) -> str:
    where = "here" if here else "on"
    if role == "main artist":
        return "leads this record" if here else "leads"
    if "producer" in role:
        role = "producer"
    if role in CREDITED:
        return f"is credited here as {CREDITED[role]}" if here else f"is credited as {CREDITED[role]} on"
    if role == "soloist":
        return f"is a soloist {where}"
    if role in {"featuring", "guest"}:
        return f"guests {where}"
    if role == "band":
        return f"plays in the band {where}"
    if role == "programmed":
        return f"is credited with programming {where}"
    if "vocal" in role or role == "voice":
        return f"sings {where}"
    if role == "performer":
        return f"performs {where}"
    return f"plays {role} {where}"


def clean(name: str) -> str:
    return re.sub(r"\s*\(\d+\)$", "", name)


def end(text: str) -> str:
    return text if text.endswith((".", "!", "?")) else text + "."


def same_lead(person: str, artist: str) -> bool:
    a, b = common.norm(person), common.norm(artist)
    return bool(a) and bool(b) and (a.startswith(b) or b.startswith(a))


def describe(person: str, pick_role: str, anchor: dict, anchor_role: str) -> str:
    person = clean(person)
    title = anchor["title"]
    by = f"{title} by {anchor['artist']}".rstrip(".")
    if anchor_role == "main artist" and same_lead(person, anchor["artist"]):
        if pick_role == "main artist":
            return end(f"Also by {anchor['artist']}: {title.rstrip('.')}")
        return end(f"{person} {phrase(pick_role, True)} and leads {title.rstrip('.')}")
    if pick_role in CREDITED and anchor_role == pick_role:
        return end(f"{person} is credited as {CREDITED[pick_role]} here and on {by}")
    if anchor_role == "main artist":
        return end(f"{person} {phrase(pick_role, True)} and shares the lead credit on {by}")
    return end(f"{person} {phrase(pick_role, True)} and {phrase(anchor_role, False)} {by}")


def main(site_id: str = "funk") -> None:
    site = SITES[site_id]
    picks = common.load_json(site.out / "picks.json")
    links = common.load_json(site.out / "connections.json")
    catalog = {a["id"]: a for a in common.load_json(site.catalog)}
    notes = {}
    for p in picks:
        by_anchor: dict[str, list[dict]] = defaultdict(list)
        for h in links.get(str(p["master_id"]), []):
            pr, ar = role(h["pick_roles"]), role(h["anchor_roles"])
            if pr and ar:
                by_anchor[h["anchor"]].append({**h, "pr": pr.lower(), "ar": ar.lower()})
        ranked = sorted(
            by_anchor.items(),
            key=lambda kv: (
                -len({h["person"] for h in kv[1]}),
                not any("main artist" in (h["pr"], h["ar"]) for h in kv[1]),
                all(h["pr"] in {"producer", "arranged", "conductor"} for h in kv[1]),
            ),
        )
        chosen = []
        for anchor_id, hits in ranked[:MAX_ANCHORS]:
            h = sorted(hits, key=lambda x: x["pr"] != "main artist")[0]
            chosen.append(
                {
                    "id": anchor_id,
                    "note": describe(h["person"], h["pr"], catalog[anchor_id], h["ar"]),
                    "sources": [h["pick_release"], h["anchor_release"]],
                }
            )
        if chosen:
            notes[str(p["master_id"])] = chosen
    common.save_json(site.out / "anchor_notes.json", notes)
    print(
        f"{len(picks)} picks, {len(notes)} with anchors, {sum(len(v) for v in notes.values())} notes"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    main(parser.parse_args().site)
