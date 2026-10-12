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
    return sorted(
        by_key.values(), key=lambda l: common.norm_key(l["artist"], l["title"])
    )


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
