"""Fatback gems stage 6 helper: print, per album, only the facts that passed
both checks (quote found on the raw page, and the second pass found the claim
supported), plus the album fields and their second-pass status.

Consumes the site's out/facts/ and out/quote_check.json.
Run: python3 -m scripts.gems.usable [--site funk|jazz] <master_id> [<master_id> ...]
"""

import argparse

from scripts.gems.sites import SITES
from scripts.recs import common

QUOTE_OK = {"verbatim", "near", "discogs"}


def usable(master_id: str, quotes: dict, site_id: str = "funk") -> tuple[dict, dict, list[dict]]:
    facts_dir = SITES[site_id].out / "facts"
    record = common.load_json(facts_dir / f"{master_id}.json")
    check_path = facts_dir / f"{master_id}.check.json"
    check = common.load_json(check_path) if check_path.exists() else {"facts": [], "fields": {}}
    passed = {f["index"] for f in check["facts"] if f["result"] == "pass"}
    quoted = {q["index"] for q in quotes.get(master_id, []) if q["status"] in QUOTE_OK}
    keep = [
        {"i": i, **f}
        for i, f in enumerate(record["facts"])
        if i in passed and i in quoted
    ]
    return record, check, keep


def main(master_ids: list[str], site_id: str = "funk") -> None:
    quotes = common.load_json(SITES[site_id].out / "quote_check.json")
    for master_id in master_ids:
        record, check, keep = usable(master_id, quotes, site_id)
        fields = check.get("fields", {})
        print(f"## {master_id} {record['artist']} - {record['title']} [{record['status']}, {check.get('verdict')}]")
        for key in ("origin_country", "original_year", "original_label", "vocal_balance"):
            print(f"  {key}: {record.get(key)} ({str(fields.get(key, '-'))[:40]})")
        if check.get("field_details"):
            print(f"  field notes: {check['field_details'][:300]}")
        if record.get("notes"):
            print(f"  notes: {record['notes'][:300]}")
        for f in keep:
            print(f"  [{f['i']}] {f['claim']}\n      {f['source_url']}")
        print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=sorted(SITES), default="funk")
    parser.add_argument("master_ids", nargs="*")
    args = parser.parse_args()
    main(args.master_ids, args.site)
