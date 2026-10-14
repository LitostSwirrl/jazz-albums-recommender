"""Jazz gems: shortlist of scored candidates, before verification and Spotify.

Consumes scripts/gems/cache/jazz/scored.json, scripts/recs/cache/taste_profile.json
and scripts/recs/cache/lastfm.json. Produces scripts/gems/out/jazz/shortlist.json.
Run: python3 -m scripts.gems.jazz.shortlist
"""

from collections import Counter

from scripts.gems.jazz.order import order_picks
from scripts.gems.sites import SITES
from scripts.recs import common
from scripts.recs.build_recommendations import Context, build_context, cap_key

NON_ALBUM = {"Single", "EP", "Comp", "Compilation", "Promo", "Smplr"}
RECS_CACHE = common.ROOT / "scripts" / "recs" / "cache"


def not_owned(c: dict, owned_keys: set[str], owned_ids: set[str], url_field: str) -> bool:
    if common.norm_key(c["artist"], c["title"]) in owned_keys:
        return False
    return common.spotify_album_id(c.get(url_field) or "") not in owned_ids


def _eligible(c: dict, owned_keys: set[str]) -> bool:
    return (
        not NON_ALBUM & set(c.get("formats") or [])
        and "Jazz" in (c.get("genres") or [])
        and not_owned(c, owned_keys, set(), "spotify_url")
    )


def shortlist(cands: list[dict], ctx: Context, owned_keys: set[str], limit: int = 400) -> list[dict]:
    pool = [c for c in cands if _eligible(c, owned_keys)]
    return order_picks(pool, ctx)[:limit]


def main() -> None:
    site = SITES["jazz"]
    scored = common.load_json(site.cache / "scored.json")["candidates"]
    profile = common.load_json(RECS_CACHE / "taste_profile.json")
    lastfm = common.load_json(RECS_CACHE / "lastfm.json")
    ctx = build_context(profile, lastfm, {}, {})
    owned_keys = set(profile["owned"]["norm_keys"])

    rated = [c for c in scored if c.get("passes_rating")]
    eligible = [c for c in rated if _eligible(c, owned_keys)]
    picked = shortlist(rated, ctx, owned_keys)

    out = site.out / "shortlist.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    common.save_json(out, picked)

    per_artist = Counter(cap_key(c["artist"]) for c in picked)
    bad = sum(
        bool(NON_ALBUM & set(c.get("formats") or [])) or "Jazz" not in (c.get("genres") or [])
        for c in picked
    )
    print(f"passes_rating {len(rated)}; eligible {len(eligible)}; shortlisted {len(picked)} -> {out}")
    print("distinct cap_key artists:", len(per_artist))
    print("max per cap_key artist:", max(per_artist.values(), default=0))
    print("non-album or non-jazz among shortlisted:", bad)
    print("year None:", sum(c.get("year") is None for c in picked))
    print(
        "lead-sourced:",
        sum(any(s.startswith("lead:") for s in c.get("sources") or []) for c in picked),
    )
    print(
        "by decade:",
        dict(
            sorted(
                Counter(c["year"] // 10 * 10 for c in picked if c.get("year") is not None).items()
            )
        ),
    )
    print("affinity > 0:", sum(c["affinity"] > 0 for c in picked))


if __name__ == "__main__":
    main()
