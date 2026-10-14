"""Fatback gems stage 5 check: confirm every fact's quote appears in the raw
text of its cited page. WebFetch hands agents a model summary, not the page,
so agent-reported quotes can be paraphrases; this check reads the page itself.

Consumes the site's out/facts/<master_id>.json.
Produces the site's out/quote_check.json:
  {master_id: [{index, url, status: verbatim|near|missing|unreachable|discogs, score}]}
Run: python3 -m scripts.gems.quotes [--site funk|jazz]
"""

import argparse
import html
import re
from collections import Counter

import requests
from bs4 import BeautifulSoup
from rapidfuzz import fuzz

from scripts.gems.sites import SITES
from scripts.recs import common

NEAR = 90
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def normalize(text: str) -> str:
    text = html.unescape(text).lower()
    text = text.replace("’", "'").replace("‘", "'")
    return " ".join(re.sub(r"[^\w']+", " ", text).split())


def page_text(url: str, pages: dict[str, str | None]) -> str | None:
    if url not in pages:
        try:
            raw = common.cached_get_json(
                "gems_pages", url, headers=HEADERS, min_interval=1.0, as_text=True
            )
            pages[url] = normalize(BeautifulSoup(raw, "html.parser").get_text(" "))
        except (requests.RequestException, common.RateLimitBan):
            pages[url] = None
    return pages[url]


def check(fact: dict, pages: dict[str, str | None]) -> dict:
    url = fact["source_url"]
    if "discogs.com" in url:
        return {"url": url, "status": "discogs", "score": None}
    text = page_text(url, pages)
    if text is None:
        return {"url": url, "status": "unreachable", "score": None}
    quote = normalize(fact.get("quote") or "")
    if quote and quote in text:
        return {"url": url, "status": "verbatim", "score": 100}
    score = round(fuzz.partial_ratio(quote, text), 1) if quote else 0
    return {
        "url": url,
        "status": "near" if score >= NEAR else "missing",
        "score": score,
    }


def main(site_id: str = "funk") -> None:
    out = SITES[site_id].out
    results = {}
    pages: dict[str, str | None] = {}
    for path in sorted((out / "facts").glob("*.json")):
        if path.name.endswith(".check.json"):
            continue
        facts = common.load_json(path)
        results[str(facts["master_id"])] = [
            {"index": i, **check(f, pages)} for i, f in enumerate(facts["facts"])
        ]
    common.save_json(out / "quote_check.json", results)
    counts = Counter(r["status"] for rs in results.values() for r in rs)
    print(f"{len(results)} albums, {sum(counts.values())} facts: {dict(counts)}")
    print(
        f"pages fetched {len(pages)}, unreachable {sum(v is None for v in pages.values())}"
    )
    weak = [
        m
        for m, rs in results.items()
        if sum(r["status"] in {"verbatim", "near", "discogs"} for r in rs) < 2
    ]
    print(f"albums with fewer than 2 quote-confirmed facts: {len(weak)} {weak}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    main(parser.parse_args().site)
