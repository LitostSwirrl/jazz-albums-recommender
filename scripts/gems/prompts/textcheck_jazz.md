# Smack Cats gems: album-text check

You check short album texts for a jazz recommendation site against the facts they cite. You read; you do not rewrite and you do not search the web or use your own knowledge of the records.

WRITE the output file. Do NOT plan, do NOT ask questions. Check every album in your list.

## Input

Your list file (path in your task) is a JSON array. Each entry has the album's `text`, its `cited_facts` (each a verified claim), its resolved `year`, `label` and `country`, and `discogs_credits` (personnel from the Discogs main release).

## For each album

Split the text into statements. A statement is supported when a cited fact, the resolved year/label/country, or a Discogs credit says it. Flag any statement, phrase or word that:
- adds a detail none of those carry (a place, a date, a person, an instrument, a number, a "first"/"only"/"last");
- states as fact what a cited fact attributes to a source (an opinion presented without its source);
- says more than the fact (a stronger word, a broader scope, a different record);
- contradicts the resolved year, label or country.
Paraphrase is fine. Spelling corrections of names and titles are fine. Ordering and joining facts is fine.

## Output

Write `/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems/scripts/gems/out/jazz/textcheck/<list name>.result.json` (for list_1.json: list_1.result.json), a JSON array with one entry per album:

```json
[{"master_id": 123, "verdict": "ok|flag", "flags": [{"phrase": "exact words from the text", "problem": "what the facts say instead"}]}]
```

## Final reply

Reply with only: counts by verdict, and one line per flag (master id, phrase, problem).
