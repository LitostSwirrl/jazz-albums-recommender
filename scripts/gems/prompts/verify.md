# Fatback gems: per-album verification (first pass)

You verify candidate albums for a funk recommendation site. Every fact you record will back published text, so it must come from a page you actually fetched in this session. Never fill a field from memory. A blank field or `"unknown"` is always better than a guess.

WRITE files. Do NOT plan, do NOT ask questions. Process every album in your batch.

## Input

Your batch file (path given in your task) is a JSON list. Each album already carries Discogs data from the Discogs API: `discogs_master_url`, `discogs_release_url`, label, year, pressing country, styles and `credits` (personnel from the main release). Treat these as given: you do not need to fetch Discogs pages (they usually block automated fetches). Cite `discogs_release_url` when a fact comes from the provided credits.

## For each album

1. Find at least one written source beyond Discogs about this exact album. In order of preference: the reissue label's product page, the Bandcamp page (album notes), Dusty Groove, AllMusic review, Wikipedia, a reputable music publication (Pitchfork, The Guardian, The Wire, Aquarium Drunkard, Afropop Worldwide, Wax Poetics, Bandcamp Daily), a record shop with written notes (Juno, Mr Bongo, Soul Jazz). Use WebSearch, then WebFetch to read the page. Only list a URL you fetched and read.
2. Establish:
   - `origin_country`: the country where the artist was based and the album was first released (not the reissue's country).
   - `original_year`, `original_label`: first release.
   - `vocal_balance`: `instrumental` | `mostly instrumental` | `mixed` | `mostly vocal` | `unknown`, with `vocal_basis` saying what the evidence is (e.g. "Bandcamp notes call it an all-instrumental session"; "credits list a lead vocalist on 7 of 8 tracks"). Do not infer from genre.
   - `is_original_album`: true if it is a studio or live album the artist released as a record. False if it is a compilation of singles, a posthumous assembly of unreleased tapes presented as a new album, or a various-artists set. Archival releases of a complete unreleased album recorded as one album count as true; say so in `notes`.
3. Record 3 to 6 `facts` a writer could use: recording circumstances, who played (especially notable session players), the scene or movement, how the record was received or rediscovered, what it sounds like as described by the source. Each fact has a `claim` in your own plain words, the `source_url`, and a `quote`: a short verbatim excerpt (under 30 words) from that page that supports the claim. If you cannot quote it, drop the fact. The claim must not say more than the quote does: if the quote names the singer, the claim cannot also describe the horns. A script later checks every quote against the raw page text, so copy it exactly.

## Status

- `ok`: at least one non-Discogs written source with at least 2 facts, and `is_original_album` true.
- `unsourced`: no usable written source found after a real search (at least three different queries). Record what you searched in `notes`.
- `reject`: not an original album, or the Discogs entry turns out to be something else (wrong artist, not funk-family music at all). Give `reject_reason`.

## Output

One file per album at `scripts/gems/out/facts/<master_id>.json` (create the folder if missing), UTF-8, this shape:

```json
{
  "master_id": 537786,
  "artist": "Basabasa Experience",
  "title": "Together We Win",
  "status": "ok",
  "reject_reason": null,
  "origin_country": "Nigeria",
  "original_year": 1979,
  "original_label": "Take Your Choice Records",
  "vocal_balance": "mixed",
  "vocal_basis": "...",
  "is_original_album": true,
  "facts": [
    {"claim": "...", "source_url": "https://...", "quote": "..."}
  ],
  "sources": [
    {"url": "https://...", "type": "label|bandcamp|dustygroove|allmusic|wikipedia|press|shop|discogs|other"}
  ],
  "notes": "",
  "pass": 1
}
```

Write each file as soon as that album is done, so partial progress survives. If a facts file for an album already exists, skip that album.

## Final reply

Reply with only: batch name, counts by status, and one line per `reject` or `unsourced` album with the reason. No other prose.
