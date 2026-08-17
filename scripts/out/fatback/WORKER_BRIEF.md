# Fatback album research worker brief

You are verifying draft catalog entries for a funk/soul album guide and writing a short factual description for each. The draft entries were written from memory and may contain errors in year, label, title spelling, or artist credit. Your job: verify every fact against sources, correct the draft, and write the description from verified facts only.

## Sources
Use web search and page fetches. Wikipedia is the primary source; Discogs and AllMusic fill gaps (original label, personnel). Do not use fan wikis or lyrics sites as the only source for a fact.

## Per album
1. Confirm the album exists as a real studio/live release by that artist. If you cannot confirm it, set `"verified": false` with a `"reason"` and stop — do not write a description from memory.
2. Verify and correct: `title` (published spelling/punctuation), `artist` (credit as on the release), `year` (original release year), `label` (original release label).
3. Keep `id`, `artistId`, and `era` exactly as given — never change them. If the corrected year falls outside the era's year range (below), set `"eraConflict": true`.
4. Refine `genres`: 2-3 lowercase tags.
5. Write `albumDNA`: 2-3 sentences of verified facts. Good material: precise release date, key personnel with instruments, chart positions, certifications, notable production or session facts, National Recording Registry entries, what a famous track on it is. Plain neutral English. No opinions, no marketing language ("legendary", "masterpiece"), no emojis, no invented facts. Every claim must come from a source you actually read.
6. Record `sources`: the URLs you used (2+ per album when possible).
7. Record `corrections`: short note when you changed year/label/title/artist from the draft, else empty string.

## Era year ranges (for the eraConflict check only)
- soul-jazz-roots: 1956-1966
- classic-funk: 1965-1974
- jazz-funk: 1969-1979
- pfunk-boogie: 1975-1984
- rare-groove-revival: 1985-2009
- new-pocket: 2010-2026

## albumDNA style examples (match this register)
- "Green Onions (October 1962) was Booker T. & the M.G.'s debut and the first album Stax ever released, played by Booker T. Jones on Hammond M3 organ, Steve Cropper on guitar, Lewie Steinberg on bass and Al Jackson Jr. on drums. The all-instrumental set became Stax's first charting album at number 33 on the Billboard 200, and the title track, a twelve-bar blues Jones wrote at 17, reached number 3 pop and number 1 R&B. The Library of Congress added the album to the National Recording Registry in 2012."
- "Recorded on 25 April 1960 and held back until 1963, Back at the Chicken Shack sets Jimmy Smith's Hammond organ against Stanley Turrentine's tenor saxophone, with Kenny Burrell on guitar and Donald Bailey on drums. It came out of the same session as Midnight Special, and the eight-minute title blues opens the record."

## Output
Write a JSON array to the output path you were given, one object per input album, preserving input order:

```json
{
  "id": "...",
  "title": "...",
  "artist": "...",
  "artistId": "...",
  "year": 1971,
  "label": "...",
  "era": "...",
  "genres": ["...", "..."],
  "albumDNA": "...",
  "verified": true,
  "eraConflict": false,
  "corrections": "",
  "sources": ["https://...", "https://..."]
}
```

Plain UTF-8 JSON, 2-space indent. WRITE the file — do not just plan. Your final reply: one line per album in the form `id: OK` / `id: CORRECTED (what)` / `id: UNVERIFIED (why)` / `id: ERA-CONFLICT (year)`.
