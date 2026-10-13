# Fatback Hidden Gems — Progress

End goal and plan: `2026-10-12-fatback-gems-design.md`.

## Status

Phase 1 done 2026-10-13. Phase 2 waiting on the Spotify rerun (Spotify blocked until ~23:29 2026-10-13). Phase 3 first pass done; top-up round, retries and second pass next.

## Decisions

- 2026-10-12 rulings: Albums + Paths only; canon as anchors only; Spotify mandatory; global funk.
- Want/own ratio dropped from the gem definition: in the 9-record probe it did not separate canon from gems. Owner count summed across pressings did.
- Spotify checked in the Taiwan market (Joseph's market). The probe showed no TW/US difference on 9 records.
- Reddit mining held back for v1.

## Steps done

- Diagnosis: catalog was drafted from memory, then verified against Wikipedia-heavy sources; both steps favor canon.
- Calibration probe (script in session scratchpad, results tabled in the design doc).

## Phase 1 log (2026-10-13)

**What.** `scripts/gems/harvest.py`: Discogs master search per style (Funk, Afrobeat, Soul-Jazz, Jazz-Funk, Boogaloo, Samba Soul, Bayou Funk, P.Funk) sorted by owners, down to a 500-owner floor; plus full catalog sweeps of 16 reissue labels, each album title traced to its master. 7,932 candidate albums (styles 10,488 source hits, labels 1,028). `scripts/gems/score.py`: anchors resolved 198/200 (unresolved: Brother Jack McDuff Live!, Funk Overload — still excluded by artist+title key). Cutoff fixed at **2,020 owners** (19/198 anchors under it, 9.6%). 5,152 candidates in the band [500, 2,020); 1,263 rated (top 1,000 by wants ∪ top 1,000 by want/own ratio).

**Why / decisions.**
- Discogs search returns owner and want counts per master, identical to the per-pressing sums from the probe (9,502 / 1,779 / 2,863 matched exactly). So obscurity costs no per-album calls; style search became the main source.
- Session-player credits moved from harvest to Phase 4 anchor linking: style search already covers the candidates they would add, and credits are needed for linking anyway (main-release credits are stored on every rated candidate).
- Label titles that did not resolve to a master (2,189, saved in `cache/label_unresolved.json`) are mostly singles, remixes, DJ edits and non-funk; accepted as a loss.
- Anchor matching takes the exact-title match with the most owners (first-hit matching had picked singles/duplicates, e.g. Green Onions at 15 owners). Live at the Apollo pinned to master 65036 (Discogs files the 1963 album as "The James Brown Show (Live At The Apollo)").
- Known residual mismatch: Fela "Zombie" resolved to a 29-owner master; affects calibration by at most one rank.
- Cutoff came out at 2,020, not the starting 6,000: 64/198 anchors sit under 6,000, mostly 2000s+ jam/new-pocket bands whose audience streams rather than logs vinyl. Rule followed as approved. Effect: crate-digger favorites like Witch "Lazy Bones!!" (3,949), Lafayette Afro Rock Band "Malik" (5,607), Erkin Koray (2,862) are out; Ebo Taylor "Love and Death" (1,779) is in. Owner count also understates modern records, so modern candidates under 2,020 are less obscure than old ones at the same count; watch the decade spread at shortlist.
- Rate limiting: the parallel jazz-gems session (worktree `jazz_albums_recommends-jazz-gems`) shares DISCOGS_TOKEN. `_get` paces 1.5 s and retries 429/5xx (60 s / 10 s backoff, 6 tries). Messaged that session about it.
- Uncommitted sister-site header changes (Header.tsx, both configs, site.ts) predate this work; not ours, kept out of our commits.

**Rating result.** 1,263 rated, 0 errors, 1,105 pass (rating ≥ 4.2, ≥ 15 votes; median votes 51). Decades: 1960s 87, 1970s 761, 1980s 214, 1990s 14, 2000s 16, 2010s 13. Countries (Discogs search field): US 655, UK 60, France 57, Japan 56, Brazil 54, Nigeria 52, Italy 28, Germany 24, Ghana 18, others below 10. Styles include off-genre passengers from label sweeps (Disco 221, Easy Listening 42, Spiritual Jazz 48) — Phase 2 shortlist requires a funk-family style. Modern records are thin because both owner count and the wants-based rating queue favor old pressings; Phase 2 shortlist reserves room for them.

## Phase 2 log (2026-10-13, in progress)

**Modern rating pass.** The 1990s–2020s were thin (43 passing) because the rating queue ranked by wants, which old pressings dominate. `score.py --modern-from 1995` also rates every funk-family candidate in the owner band from 1995 on (825 added). Result: 2,051 rated, 0 errors, **1,513 pass**. Decades: 1960s 87, 1970s 761, 1980s 214, 1990s 38, 2000s 113, 2010s 174, 2020s 126.

**Spotify TW check.** `scripts/gems/spotify.py` reuses the title/artist similarity check from `fetch_funk_spotify.py`. It rejects a match when the Spotify title adds an edition word (live, remix, dub, instrumentals…), when Spotify files it as a compilation under a different title, or when it was released over a year before the original. When the four strict queries fail, a loose fallback searches title plus the artist's most distinctive word and accepts a result only if the title similarity is at least 0.95 and they share a distinctive artist word (for example, Discogs "T.P. Orchestre Poly-Rythmo De Cotonou" vs Spotify "T. P. Orchestre Poly-Rythmo"). Loose matches are flagged (`score: "loose"`) for Phase 3 to confirm.

**Spotify ban 2026-10-13.** The first Spotify run (0.15 s between searches) stopped at ~300/1,513 at 03:22. It looked like a power-outage hang, but a probe at 11:05 showed HTTP 429 with Retry-After 44,639 s (~12.4 h): Spotify had blocked the app, and the shared helper `common.cached_get_json` was silently sleeping out the wait. Fixes: the helper now raises `RateLimitBan` when the wait exceeds 300 s; Spotify pacing is 0.5 s. A background job probes at 23:40 and reruns the check only if Spotify answers 200. The 682 cached responses replay free.

**Provisional shortlist (Spotify pending).** To use the wait, `shortlist.py --skip-spotify --size 340` builds `out/shortlist_provisional.json` without the Spotify condition. At 340, after the ~75% match rate seen in the first 300, about 250 should survive. Phase 3 verifies these now; the final shortlist keeps only the ones with a Spotify match.

**Spread quotas.** The first provisional list, ranked purely by weighted rating, had Africa 27, Latin America 22, Asia 17, 1960s 8, 1990s 2. The cause was not quality: every eligible album already passes the rating gate, but US records carry more votes and so rank higher. That fell short of the "global funk" ruling, so `shortlist.py` now fills minimum quotas first, each by rating: 50 each for Africa, Latin America & Caribbean, and Asia & Middle East; 20 each for the 1960s and 1990s; 40 modern (1995+). The rest fills by rating. Result: North America 101, Europe 88, Africa 50, Asia 50, Latin America 46 (the whole eligible pool), other 5; 1960s 20, 1970s 166, 1980s 68, 1990s 20, 2000s 8, 2010s 35, 2020s 23. Weighted rating 4.24–4.72. Region is still the Discogs pressing country; "Europe" includes UK reissues of African and Brazilian records, which Phase 3 reassigns by origin.

## Open

- None blocking.

## Phase 3 log (2026-10-13, in progress)

**Setup.** `scripts/gems/batches.py --provisional` splits the 340 into 14 batches of 25, pre-filled with Discogs URLs, credits, label, year and pressing country (workers never need Discogs pages, which block automated fetches). Albums that already have a facts file are skipped, so reruns resume. Worker rules: `scripts/gems/prompts/verify.md`; re-check rules: `scripts/gems/prompts/check.md`.

**Three checks per album.**
1. Sonnet worker (first pass): finds at least one written source beyond Discogs, records origin country, original year and label, vocal balance with its evidence, whether it is an original album, and 3–6 facts, each with a source URL and a verbatim quote.
2. `scripts/gems/quotes.py` (code, no model): downloads each cited page's raw text and confirms each quote is on it. Added after the pilot worker reported that WebFetch hands it a model summary of the page rather than the page itself, so its "verbatim" quotes might be paraphrases.
3. A second, independent Sonnet worker: given that the quotes are present, does each quote support its claim as worded; are origin, year, label and vocal balance confirmed; are the sources about this exact record.

**Pilot (batch 01, 25 albums, all African by the quota order).** 25 ok. Quote check: 117 facts, 114 verbatim, 3 near, 0 missing, 39 pages all reachable. One fact claimed more than its quote (Vis-A-Vis: a claim about horns and synths backed by a quote naming only the singer); the worker rules now say the claim cannot exceed the quote. Vocal balance in the pilot: mixed 11, mostly vocal 10, unknown 3, mostly instrumental 1. Watch item: the instrumental-lean ruling (≥ ~64% instrumental among final picks) may be hard to meet with the African and Latin quotas; check the pool-wide balance once all batches are in.

**First pass, all 14 batches (2026-10-13).** 335 of 340 facts files written; 5 from batch 09 never got one (search budget). Status: ok 285, unsourced 30, reject 20. Quote check over all files: 1,542 facts, 1,538 verbatim, 3 near, 1 Discogs; 487 pages, none unreachable, none missing. Second pass done for batch 01 only: 21 pass, 4 fix, 0 fail; the five failed facts each claimed one step past their page (a joint-review score, an undated year, an unnamed role). Rule for writing: use only facts that pass both checks.

- Rejects (20) follow the rules: archival assemblies (Split Decision Band, Universal Togetherness Band, James Mason, Patrick Cowley, The J.B.'s *More Mess*, Grant Green *Funk in France*), wrong record (Lee Morgan 2021 box), edits record (Arşivplak), and records Discogs tags as funk that are not (Dr. John *Afterglow*, Mark Murphy, Ultra Naté, Ornatos Violeta, Natacha Atlas, Zoo, Kelela, Amaarae, Peter Cat x2, Théodora, Piccioni *Camille 2000*).
- Search budget: Claude Code capped WebSearch at about 200 calls per session, shared by all agents; it ran out mid-way, so later albums were sourced by direct fetch. Most of the 30 unsourced never got the required three searches. They and the 5 missing need a rerun in a fresh session.
- Weak funk fit flagged in `notes` (kept `ok`, since the status rule does not cover genre): several Brazilian bossa/MPB records from the Latin quota (Orlandivo, Osmar Milito, Jards Macalé, Tapajós/Dos Santos, Rubinho & Mauro Assumpção), Japanese city pop (Tatsuro Yamashita, Kimiko Kasai, Yasuko Agawa), Manço, Mkwaju, R. D. Burman, Swing Out Sister. Phase 4 weighs these flags.

**Instrumental shortfall.** Among the 285 ok: instrumental 29, mostly instrumental 46, mixed 70, mostly vocal 72, unknown 68. That is 26%, against the ruling of at least ~64% instrumental or instrumental-led (how the existing catalog was measured: worker-verified tags, 2026-08 pilot). The quotas pulled in Afrobeat, highlife and Brazilian records, which are mostly sung. Cheap signals tested against the 217 labelled albums:
- Release-level Discogs credits with no vocal role: 58% instrumental (vs 16% with one).
- Track-level vocal credits: worse (45%); Discogs credits are too sparse.
- Discogs files it as jazz or library music (genre Jazz, or style Library Music, Soundtrack, Fusion, Jazz-Funk, Soul-Jazz) **and** no vocal credit: **77% instrumental** (53/69). Every other group: 3–35%.

Fix: `scripts/gems/topup.py` picks 150 more from the 357 unverified eligible albums with that profile, by weighted rating, honoring the two-per-artist cap across both lists: `out/shortlist_topup.json`. All North America (79), Europe (59) and other (12); 1970s 88, 1980s 7, 2000s 9, 2010s 18, 2020s 28; weighted 4.41–4.68. Expected ~115 instrumental. Global reach comes from the quota albums already verified; Phase 4 balances the two. `batches.py` now takes `--list <file under out/>`.

**Spotify credentials.** Joseph created a second Spotify app; its first search got 429 with Retry-After 42,942 s, the original countdown minus elapsed time. The block is per developer account or IP, not per app. `.env` left unchanged; the new secret was not stored.
