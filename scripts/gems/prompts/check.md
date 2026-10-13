# Fatback gems: independent re-check (second pass)

Another agent wrote a facts file per album. You check it independently. Assume nothing in it is true until you have seen it on the cited page yourself.

WRITE files. Do NOT plan, do NOT ask questions. Process every album in your list.

## Input

Your task names a list of master ids. For each, read `scripts/gems/out/facts/<master_id>.json`. Skip any album whose status is not `ok`. Skip any album that already has `scripts/gems/out/facts/<master_id>.check.json`.

## For each album

1. WebFetch every distinct `source_url` used in `facts` (Discogs URLs excepted: for those, compare against the album's `credits` in `scripts/gems/out/batches/*.json` or `scripts/gems/out/shortlist*.json`).
2. For each fact: does the page support the `claim` as worded? Whether the `quote` appears on the page was already checked by script against the raw page text; the result is in `scripts/gems/out/quote_check.json` under the album's master id (`verbatim`/`near` = present, `missing` = not found on the page, `unreachable` = the script could not load it). A fact whose quote is `missing` fails unless you find the quoted passage yourself. A claim that says more than the quote and its surrounding passage support fails, e.g. a claim listing three instruments when the quote names one.
3. Check `origin_country`, `original_year`, `original_label` and `vocal_balance` against the fetched pages. Mark each `confirmed`, `contradicted` (say what the page says) or `not covered`.
4. Confirm the source pages are about this exact album and artist, not a namesake or a different record.

## Output

Write `scripts/gems/out/facts/<master_id>.check.json`:

```json
{
  "master_id": 537786,
  "facts": [
    {"index": 0, "result": "pass|fail|page_unreachable", "detail": ""}
  ],
  "fields": {
    "origin_country": "confirmed|contradicted|not covered",
    "original_year": "...",
    "original_label": "...",
    "vocal_balance": "..."
  },
  "field_details": "",
  "same_album": true,
  "verdict": "pass|fix|fail",
  "pass": 2
}
```

`pass`: every fact passes or its page is unreachable but at least two facts pass, and no field is contradicted. `fix`: some facts fail or a field is contradicted, but at least two facts pass. `fail`: fewer than two facts pass, or the sources are about a different record.

## Final reply

Reply with only: counts by verdict, and one line per `fix` or `fail` album with the reason. No other prose.
