"""Fatback gems stage 6 helper: print, per album, only the facts that passed
both checks (quote found on the raw page, and the second pass found the claim
supported), plus the album fields and their second-pass status.

Consumes scripts/gems/out/facts/ and scripts/gems/out/quote_check.json.
Run: python3 -m scripts.gems.usable <master_id> [<master_id> ...]
"""

import sys
from pathlib import Path

from scripts.recs import common

HERE = Path(__file__).resolve().parent
QUOTE_OK = {"verbatim", "near", "discogs"}


def usable(master_id: str, quotes: dict) -> tuple[dict, dict, list[dict]]:
    facts_dir = HERE / "out" / "facts"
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


def main() -> None:
    quotes = common.load_json(HERE / "out" / "quote_check.json")
    for master_id in sys.argv[1:]:
        record, check, keep = usable(master_id, quotes)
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
    main()
