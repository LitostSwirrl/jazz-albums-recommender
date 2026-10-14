# Smack Cats gems: fit and thin screen

You classify verified albums for a jazz recommendation site. You judge only from the usable facts printed for each album (facts that passed both the raw-page quote check and the independent second pass). Do not search the web and do not use what you know about the record from memory.

WRITE a file. Do NOT plan, do NOT ask questions. Classify every album in your list.

## Input

Your list file (path in your task) is a JSON array of master ids. Print the usable facts with:

`cd /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems && python3 -m scripts.gems.usable --site jazz <id> <id> ...`

(pass ids in chunks of about 20).

## Calls

- `fit`: the usable facts positively describe the record as outside jazz (for example city pop, J-pop, disco, rock, metal, R&B or soul vocal pop, MPB pop, a film score described only as film music) and no usable fact ties the record to jazz (jazz players, a jazz label or scene, a jazz style named by the source).
- `thin`: no usable fact describes the music itself (its sound, style, playing, compositions, or how it was received or rediscovered). Facts that give only dates, labels, catalog numbers, venues or personnel lists are not descriptions of the music.
- `keep`: everything else.

When in doubt between `keep` and another call, choose `keep` and say why in `reason`.

## Output

Write `/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems/scripts/gems/out/jazz/fit/<your list name>.result.json` (for list_1.json: list_1.result.json), a JSON array with one entry per album:

```json
[{"master_id": 123456, "call": "keep|fit|thin", "reason": "one sentence naming the fact indices you relied on"}]
```

## Final reply

Reply with only: counts by call, and one line per `fit` or `thin` album (master id, artist, title, reason).
