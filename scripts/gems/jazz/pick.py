"""Jazz gems: pick the final list from the verified, Spotify-matched shortlist.

Eligible: facts status ok, not excluded, second-pass verdict pass or fix, an
original album in a non-bootleg format, at least MIN_FACTS facts that passed
both checks, a direct Spotify album link, not owned, and a year. Shortlist
order is kept; at most MAX_PER_ARTIST per cap_key artist.

Consumes scripts/gems/out/jazz/shortlist.json, out/facts/, out/quote_check.json,
out/exclusions.json (optional), cache/jazz/spotify.json and
scripts/recs/cache/taste_profile.json. Produces scripts/gems/out/jazz/picks.json.
Run: python3 -m scripts.gems.jazz.pick
"""

import re
from collections import Counter

from scripts.gems.jazz.shortlist import RECS_CACHE, not_owned
from scripts.gems.sites import SITES
from scripts.gems.usable import usable
from scripts.recs import common
from scripts.recs.build_recommendations import cap_key

MIN_FACTS = 3
MAX_PER_ARTIST = 3
BAD_FORMATS = {"Unofficial Release", "DVD", "DVD-Video"}
SPOTIFY_ALBUM = re.compile(r"https://open\.spotify\.com/album/[A-Za-z0-9]{22}")


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def reason(
    c: dict,
    record: dict | None,
    check: dict,
    keep: list[dict],
    match: dict | None,
    exclusions: dict,
    owned_keys: set[str],
    owned_ids: set[str],
) -> str | None:
    if record is None:
        return "no facts"
    if record.get("status") != "ok":
        return f"status {record.get('status')}"
    if str(c["master_id"]) in exclusions:
        return "excluded"
    if check.get("verdict") not in {"pass", "fix"}:
        return "second pass"
    if record.get("is_original_album") is not True:
        return "not original"
    if BAD_FORMATS & set(c.get("formats") or []):
        return "format"
    if len(keep) < MIN_FACTS:
        return f"under {MIN_FACTS} usable facts"
    url = (match or {}).get("url") or ""
    if not SPOTIFY_ALBUM.fullmatch(url):
        return "no Spotify match"
    if not not_owned({**c, "spotify_url": url}, owned_keys, owned_ids, "spotify_url"):
        return "owned"
    if not is_int(record.get("original_year")) and not is_int(c.get("year")):
        return "no year"
    return None


def main() -> None:
    site = SITES["jazz"]
    shortlist = common.load_json(site.out / "shortlist.json")
    quotes = common.load_json(site.out / "quote_check.json")
    matches = common.load_json(site.cache / "spotify.json")["matches"]
    exclusions_path = site.out / "exclusions.json"
    exclusions = common.load_json(exclusions_path) if exclusions_path.exists() else {}
    owned = common.load_json(RECS_CACHE / "taste_profile.json")["owned"]
    owned_keys, owned_ids = set(owned["norm_keys"]), set(owned["spotify_album_ids"])

    dropped: Counter = Counter()
    picks: list[dict] = []
    eligible = 0
    per_artist: Counter = Counter()
    for c in shortlist:
        mid = str(c["master_id"])
        has_facts = (site.out / "facts" / f"{mid}.json").exists()
        record, check, keep = usable(mid, quotes, "jazz") if has_facts else (None, {}, [])
        match = matches.get(mid)
        why = reason(c, record, check, keep, match, exclusions, owned_keys, owned_ids)
        if why:
            dropped[why] += 1
            continue
        eligible += 1
        key = cap_key(c["artist"])
        if per_artist[key] >= MAX_PER_ARTIST:
            continue
        per_artist[key] += 1
        year = record["original_year"] if is_int(record.get("original_year")) else c["year"]
        picks.append(
            {
                **c,
                "spotify_url": match["url"],
                "origin_country": record.get("origin_country"),
                "original_year": year,
                "original_label": record.get("original_label"),
                "usable_facts": len(keep),
            }
        )

    common.save_json(site.out / "picks.json", picks)
    print(f"shortlist {len(shortlist)}; eligible {eligible}; dropped {dict(dropped)}")
    print(
        f"picked {len(picks)}; distinct artists {len(per_artist)}; "
        f"max per artist {max(per_artist.values(), default=0)}"
    )


if __name__ == "__main__":
    main()
