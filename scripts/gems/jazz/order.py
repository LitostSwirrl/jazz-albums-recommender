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
