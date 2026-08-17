# Fatback artist verification worker brief

You are verifying artist entries for a funk/soul album guide. Each input row has `id`, `name`, and `type` (`person` or `band`). Verify every fact against sources (Wikipedia primary; AllMusic/Discogs to fill gaps). Never invent a year — if you cannot source it, use null and say so in `notes`.

## Rules
- `name`: correct the spelling/canonical form if the draft is wrong (keep the form the artist records under, e.g. "Bootsy Collins", "D'Angelo"). Do not change `id` or `type` — if you believe `type` is wrong, keep it and flag in `notes`.
- `person`: `birthYear` and `deathYear` are the person's lifespan. `deathYear` null if alive.
- `band`: `birthYear` is the year the group formed. `deathYear` is the year the group definitively ended — only when there is a clear, sourced end with no later reunion or ongoing revival. If the band is active, on hiatus, or was later revived (even by one founder), use null. Example: Parliament formed 1968 and was revived by George Clinton in 2018, so its deathYear is null.
- `instruments`: for a person, 1-3 lowercase primary instruments (e.g. ["organ"], ["vocals"], ["bass", "vocals"]); for a band, exactly ["band"].
- `sources`: URLs you actually read, 1+ per artist.
- `notes`: empty string unless something needs flagging (unsourceable year, ambiguous end date, type doubt).

## Output
Write a JSON array to the output path you were given, one object per input artist, preserving input order:

```json
{"id": "...", "name": "...", "type": "person", "birthYear": 1933, "deathYear": 2006, "instruments": ["vocals"], "sources": ["https://..."], "notes": ""}
```

Plain UTF-8 JSON, 2-space indent. WRITE the file — do not just plan. Final reply: one line per artist, `id: years [note if any]`.
