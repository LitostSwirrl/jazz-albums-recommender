# Fatback Hidden Gems — Progress

End goal and plan: `2026-10-12-fatback-gems-design.md`.

## Status

Phase 1 done 2026-10-13. Phase 3 done 2026-10-13: 487 albums verified (ok 450), second pass on every ok album. Phase 2's Spotify rerun still pending (blocked until ~23:29 2026-10-13; scheduled job at 23:40). Phase 4 next, after Spotify.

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

## Phase 3 log (2026-10-13)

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

## Phase 3 round 2 log (2026-10-13)

**Retries.** The 30 unsourced facts files were deleted so the rerun picks them up: 102302, 1210144, 163860, 1701393, 174414, 189551, 210852, 224342, 235768, 2372038, 250079, 251859, 260418, 260868, 278053, 287777, 297776, 335164, 344353, 457801, 553974, 55736, 572759, 602970, 616862, 635251, 693285, 740243, 80966, 934683. `out/round2.json` = provisional 340 + top-up 150, deduped by master id (3 overlaps) = 487. `batches.py --list round2.json`: 305 already have a facts file, 182 in 8 batches (30 retries + 5 never written + 147 top-up).

**Spotify.** At session start (11:47) still blocked; the scheduled 23:40 probe-and-run job from the previous session is still waiting.

**First pass, round 2.** Two waves of four Sonnet workers (batches 01–04, then 05–08), about 50 WebSearch calls in all; the budget never ran out. 182 albums: ok 165, unsourced 9, reject 8. Pool totals over the 487: **ok 450, unsourced 12, reject 25.**
- Still unsourced (no written source about the record after three or more attempts; several blocked only by Dusty Groove/AllMusic Cloudflare): 1272529 Ivan Ave, 180162 Ben & The Platano Group, 2387101 Steve Davis, 325696 Redd Holt Unlimited, 347530 Chicken Curry, 354888 Jean-Claude Pelletier, 409107 Craig T. Cooper Project, 528896 Krystyna Prońko, 540167 Uptown Funk Empire, 55736 Rocket, 78264 Johnny Pate *Outrageous*, 934683 Fela *Fela Fela Fela*. Not worth a third round: the pool already has more ok albums than Phase 4 can use.
- New rejects: Moodymann *Anotha Black Sunday* (house EP), Cut Chemist *Sound of the Police* (DJ mix), Marvin Gaye *More Trouble* (2020 set of alternate takes), Charles Stepney *Step On Step* (posthumous demo assembly), Trees Speak *Mind Maze* (krautrock; the Soul-Jazz tag comes from the label name).
- Round 2 weak-fit and edge flags in `notes`, for Phase 4: Folamour and Felipe Gordon (house), Gotts Street Park (neo-soul), Kid Koala (turntablism), Ivan Ave (rap), Pages (soft rock), Preservation Hall Jazz Band, Herbolzheimer (big band), Shamek Farrah, Jimmy Heath, Chip Wickham, Build An Ark (spiritual jazz or hard bop), Libaek *Solar Flares* (exotica), Hamdi & Khan (Songlines says it lacks breaks). Archival albums kept as originals: Monty Alexander 1982 live (released 2020), Tony Allen / Adrian Younge (2023), Allen Toussaint *Live in Philadelphia 1975* (first issued inside a 2003 compilation; borderline under the original-album rule). Mulatu Astatke *Mochilla Presents Timeless*: original form was a 2010 DVD set.

**Quote check.** `quotes.py` over all 487: 2,427 facts, 2,413 verbatim, 6 near, 3 missing, 4 unreachable, 1 Discogs. The 3 missing (Gotts Street Park, earone.com) were found on the page by the second pass; the 4 unreachable were a rate-limited Wayback copy (read by the second pass with curl) and a MusicBrainz API query URL (210056 Mike Longo, fact 3; not citable in prose).

**Second pass, all ok albums.** 17 Sonnet workers (10 on round 1's remaining 260, 7 on round 2's 165), page fetches only, curl with a browser user agent where WebFetch got 403. **pass 406, fix 43, fail 1.**
- Fail: 734820 (Juno page behind Cloudflare; nothing could be checked, so unverified rather than disproven).
- Treat as fail: 787820 Yuji Ohno (marked fix, but `same_album: false`; the sources are about the artist and the TV series, not this record).
- Fixes are almost all one fact claiming a step past its page (a role, a date, an instrument list); the failed fact index is in each `.check.json`. Field contradictions to resolve before writing: 1023331 Claude Rodap label (Granit, not Fregate), 184946 Lemuria label (Worldblend), 327822 Judy Roberts label (Inner City), 237448 Philip Cohran vocal (Discogs credits a vocalist), 111176, 1227141, 572759, 830740, 833019, 2121070 (year conflicts).

**Vocal evidence: two standards.** Many first-pass workers set "mostly instrumental" because the credits list no vocalist and no page mentions singing. In the 2026-08 test, that signal alone was 58% instrumental. From wave 2 on, workers prefix `vocal_basis` with STATED or INFERRED, and the round 2 second pass marks vocal balance `confirmed` only when a page states it. Round 1's second pass ran before that rule, so its "confirmed" is looser (47 of 75 confirmed, against 29 of 110 in round 2).

**Report** (`python3 -m scripts.gems.report`; Spotify not yet applied). Among the 450 ok:
- Vocal: instrumental 79, mostly instrumental 106, mixed 97, mostly vocal 88, unknown 80. Instrumental-or-led 185 (41%) on the first-pass labels; 76 (17%) with the vocal balance confirmed by the second pass.
- Region by origin country: North America 177, Europe 121, Latin America & Caribbean 51, Africa 49, Asia & Middle East 45, other 7.
- Instrumental-or-led by region: North America 91, Europe 67, Latin America 11, Asia 11, Africa 2, other 3.
- Decade: 1960s 18, 1970s 245, 1980s 72, 1990s 14, 2000s 17, 2010s 43, 2020s 41.

**Reachability of the final 150.** The target of at least ~64% needs 96 instrumental-or-led picks. On first-pass labels (the same kind of worker tag the 2026-08 catalog figure came from), 185 qualify; at the ~75% Spotify match rate seen in the first 300, about 139 remain, so 96 is reachable. A global spread is reachable only by spending the other ~54 slots mostly outside North America and Europe: instrumental records from Africa (2), Latin America (11) and Asia (11) are scarce, so the African picks will be mostly sung. A plausible shape is about 75 North American and European instrumental records, about 20 non-Western instrumental records, and about 45 non-Western records with vocals, which puts roughly a third of the list outside North America and Europe. On the strict standard (vocal balance stated on a page), 76 qualify, about 57 after Spotify, so 64% is not reachable without accepting inferred evidence.

**Next.** Spotify (job at 23:40), then Phase 4.

**Spotify, second ban (2026-10-14).** The scheduled 23:40 job never probed: it crashed on `status`, a read-only variable in zsh. At 01:38 a manual probe got HTTP 200, and the full check (1,513 candidates, 0.5 s pacing) started. Six minutes and 698 new searches later, Spotify banned the account again with Retry-After 86,025 s (~24 h, until about 01:38 CST 2026-10-15). Changes: `spotify.py` paces 2.0 s and takes `--list round2.json` to check only the 487 albums in the pool. A dry run against the cache shows the restricted run needs at most 233 new searches (82 albums), about 8 minutes. A background job probes at 01:50 CST 2026-10-15 and runs `python3 -u -m scripts.gems.spotify --list round2.json` only on HTTP 200 and only if no Spotify check is already running. If this session is gone by then, the job dies with it, and the Phase 4 session runs the check itself.

## Phase 4 log (2026-10-14, in progress)

**Order.** Spotify stays blocked until ~01:38 CST 2026-10-15, so Phase 4 starts with the parts that do not depend on it: anchor connections from Discogs credits, a usable-facts helper, the field contradictions, and the funk-fit pre-filter. The final pick and the writing wait for the Spotify result.

**Spotify results from cache.** A dry run of the matcher over cached responses settles 404 of the 487 albums without new calls (285 matched, 119 rejected); 83 still need searches. Spot-check of the 10 picks with loose or below-1.0 matches: 9 right, 1 wrong (216006 Umiliani matched the *Outtakes* album; "outtakes" added to the edition words). Sample of 15 rejections: 4 false. The cause was the shared title normalizer, which dropped every character outside a–z/0–9, so accented, Japanese and Cyrillic titles compared as fragments or empty strings (an empty artist name even matched any artist). `spotify.py` now has its own Unicode-aware comparison (NFKC, accents folded, non-Latin letters kept, each side of a Discogs "A = B" title compared as well as the whole), accepts a near-exact title when the artist name has no Latin letters, and checks the date against the facts file's verified year when that is earlier than Discogs's. Net effect on cached results: Fela *Why Black Man Dey Suffer* now matches; Resavoir now matches the 2019 album its facts describe.

**Anchor links.** `scripts/gems/connections.py` (first run silently found nothing: `.env` was not loaded and the KeyError was swallowed). Links are people credited on both main releases (main artist, release or track credits), engineering and design roles excluded. 185 of 487 candidates link to at least one anchor; most common: Fred Wesley, Ralph MacDonald, Herbie Hancock, Bosco Mann, Bernard Purdie.

**Fit and thin rule.** `out/exclusions.json` (106 entries, each with a reason) holds every editorial drop. Rule, applied after a Sonnet classification of all eligible albums and a main-loop review of every non-fit call: exclude when the usable facts positively describe a genre outside funk and soul (spiritual, free, modal or avant-garde jazz, hard bop, bossa/MPB/lounge, city pop, house, hip hop, salsa, Latin or yacht rock, standards, exotica, folk) and nothing ties the record to funk or soul; exclude as thin when no usable fact describes the sound. Soul, R&B, soul-jazz, library/soundtrack funk, Afro and Ethio-jazz, fusion and jazz-rock, acid jazz, samba-rock, disco and boogie stay in. Also excluded: not-original albums (box-set or DVD first issues, re-edits) and the two second-pass failures. `out/field_resolutions.json` settles the 10 contradicted fields.

**Pick (Spotify known for 404 albums only).** `scripts/gems/pick.py` (a duplicate-pick bug, which let the same album fill two slots, fixed). Eligible 181; picked 111 at 62% instrumental-or-led: North America 37, Europe 33, Africa 17, Latin America 16, Asia 6, other 2. The cut is the instrumental supply: most top-up albums were jazz or library records with no funk tie. 65 eligible albums await Spotify, 36 of them instrumental-led and 14 Asian, so the final size and share are settled after the restricted run.

**Writing.** `scripts/gems/usable.py` prints only the facts that passed both checks. Texts in `out/texts.json` ({master_id: {text, facts}}), written in the main loop, each claim traced to listed fact indices. 46 written so far.

**Writing done for the current picks.** 108 texts, each checked sentence by sentence against its listed facts in the main loop. Errors caught in that review and fixed: instruments, band names and "first album" claims not in the facts (Larry Young on organ, "Incognito guitarist", "trumpeter", "Australian band"), one fact borrowed from a sister album's file, unattributed opinions. Writing also exposed fit and thin cases the earlier pass missed (the city pop records whose notes carried no flag, Herbolzheimer *Waitaminute*, Snarky Puppy, Richard Groove Holmes); all went to `exclusions.json` under the same rule.

**Anchor notes.** `scripts/gems/anchor_notes.py` turns shared credits into one template sentence per link ("X plays trombone here and plays trombone on Title by Artist"), with both Discogs release URLs as sources; songwriting credits do not count (they link covers), Discogs name suffixes like "(3)" are stripped, and a same-leader link reads "Also by X: Title". 30 of 108 picks get 49 notes; the rest get none (no shared performer, producer or arranger).

**Site data.** `scripts/gems/integrate.py` writes the picks into `src/sites/funk/data/albums.json` (tier, country, anchors, discogsMasterId; spotifyUrl; YouTube search link; era from year and whether Discogs files it as jazz) and empty `albumsDetail.json` entries (tracklists are Phase 5); all 200 existing albums get tier "anchor". It replaces earlier picks on each run. `validate_site_pack.mjs` now checks, when a pack uses tiers, that every album is pick or anchor, every pick has spotifyUrl and country, and every anchor link points at an anchor album with a note (negative test: all three errors caught). `Album` gained optional tier, country, anchors, discogsMasterId. typecheck, lint, build:funk and build:jazz green (node_modules was missing; `npm ci` restored it).

**Still open.** The restricted Spotify run (background job at 01:50 CST 2026-10-15, matcher as updated today) settles 83 albums; then rerun pick → texts for any new picks → anchor_notes → integrate → validator and builds. Size/share decision for Joseph after that: the known pool gives 108 picks at 61%; the pending albums could bring it to roughly 130–150.

**Spotify without the API (2026-10-14, Joseph chose option 1).** Instead of waiting for the ban to lift, the 65 eligible albums whose matches needed new searches were looked up on open.spotify.com in a browser (logged out; the ban covers the developer API only). A Sonnet worker recorded the raw result cards (`out/spotify_web.json`, a second pass with reworded queries in `out/spotify_web2.json`); `scripts/gems/spotify_merge.py` runs them through the same best_match, loose-match and audit code as the API path and writes `cache/spotify.json` with a source per match. Ten matches the code cannot make (artist or title only in Japanese, Discogs title spelled backwards, "Jazz Is Dead 18" filed as "Tony Allen JID018", title punctuation) were checked by eye and recorded with their basis in `out/spotify_manual.json`. Found and fixed on the way: the loose fallback chose among equal-length artist words in set order, which Python randomizes per run, so results varied between runs (now sorted). The 01:50 API job was stopped so it cannot silently overwrite this result. Result: 333 matched (285 from cached API responses, 38 web, 10 manual), nothing eligible left unresolved. Not on Spotify TW after two queries: Dom Salvador e Abolição, Georges Edouard Nouel, Jackie Mittoo *Now*, Toshiki Kadomatsu, Yuji Ohno, Hiroshi Fukumura, Yutaka Yokokura, Noriki ×2, Soul Center, Caesar Frazier, Roy Ayers *Lots of Love*, Mtume, Melvin Sparks, Philip Catherine, Spin, Tonio Rubio.

**Final pick.** 22 more picks entered with the full Spotify picture; 15 failed the fit or thin rule on review and went to exclusions (city pop or house without a funk tie, smooth jazz, solo bass, prog, spiritual jazz, and records with no sound description). Stable result: **130 picks, 83 instrumental-or-led (64%)**; North America 40, Europe 36, Latin America 23, Africa 17, Asia 12, other 2; 1960s 5, 1970s 70, 1980s 15, 1990s 3, 2000s 7, 2010s 16, 2020s 14. Every eligible instrumental album is in; the 84 eligible albums left out are all vocal-led. All 130 have texts; 39 have anchor notes (65 notes). Integration falls back to Spotify's romanized name when a Discogs name has no Latin letters (Yurie Kokubu). Validator, typecheck, lint, both builds green.

**Decision (Joseph, 2026-10-14): 130 picks at 64%.** The alternative was 150 at 55%: 20 more vocal-led albums, 10 from North America and 10 from Europe, no gain in global spread. Phase 4 done.

**Next: Phase 5.** Covers and tracklists for the 130 picks with the existing scripts (resolve_cover_urls.py, fetch_covers.py --site funk, fetch_funk_tracklists.py), gaps named. Then Phase 6 (site changes). Known polish for Phase 6: the String Beat artist reads "Orkiestra PR I TV W Łodzi Dyryguje Henryk Debich" from Discogs; 91 picks have no anchor note.
