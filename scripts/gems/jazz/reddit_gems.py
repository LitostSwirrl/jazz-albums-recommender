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
