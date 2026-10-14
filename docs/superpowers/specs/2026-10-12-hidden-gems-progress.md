# Hidden Gems — Progress

## End goal
Smack Cats recommends hidden gems only (quality floor + low popularity, ranked by taste).
Non-album features off for Smack Cats; Fatback unchanged. Spec:
`2026-10-12-hidden-gems-design.md`.

## Decisions
- Gem = layered (quality + low popularity decide; taste orders). Chosen 2026-10-12.
- Canon 1000 kept, not featured.
- Cut from Smack Cats: Eras, Timeline, Jazz & Society, Connection Finder, Artists, Paths.
- Extend `scripts/recs/` rather than build a parallel pipeline (reuses 401 MB cache + tests).
- Features switched off by per-site flags, code kept, because Fatback shares it.

## Findings so far
- Discogs cache probe: 356 releases / 202 artists pass rating ≥ 4.2, count ≥ 15, haves < 2,000.
  Noise: 7" singles, non-jazz from label crawl (999 of 1,381 releases came via label), duplicate
  pressings.
- Fetcher reads the master's main release only, so haves/wants undercount.
- Uncommitted sister-site Header/config changes in the working tree predate this task; not touched.

## Spec revision 2 (2026-10-12)
The Fatback session's plan was approved and its Phase 1 had started in `scripts/gems/` when
this spec was approved. Per the approved recommendation (build shared parts once; first
session defines them), shared parts were realigned to its contracts:
- Pipeline moves from `scripts/recs/build_recommendations.py` to the shared `scripts/gems/`.
- Gem score formula (adjusted rating minus normalized popularity, Last.fm listeners, RYM and
  Pitchfork as quality evidence) dropped in favour of the shared checkable definition above.
  The Fatback calibration probe showed owner count summed across pressings separates canon
  from gems; one definition for both sites avoids two scorers.
- `gem: true` + `gemStats` replaced by the shared `tier` field.
- Separate `eras` / `timeline` / `artists` flags replaced by the shared `referencePages` flag.
- Artist names on album pages become plain text (shared behaviour), not a link to an Albums
  filter.
- Removed routes fall through to the existing 404 page (shared behaviour), not a redirect.
- Spotify search URL fallback removed; direct TW-market link required.
- "Gems in canon flagged in place" removed; canon albums are excluded from picks by definition.

## Steps
- [x] Brainstorm, design approved
- [x] Spec written
- [x] Spec reviewed by Joseph (v1)
- [x] Spec revision 2: aligned with Fatback contracts
- [x] Implementation plan: `docs/superpowers/plans/2026-10-12-smack-cats-gems.md`
- [x] Revision 2 + plan reviewed by Joseph (2026-10-12, subagent-driven execution)
- [x] Part A (jazz-only lead sources, taste ordering, era assignment): commits 9d09a31..804539c on feat/jazz-gems, each task reviewed
- [x] Part B1-B2: site parameter (8e3f19f), jazz harvest (label fix 12f37d5)
- [x] Part B3: jazz owner cutoff fixed at 1,000 (Joseph, 2026-10-14; 35c2857); 1,352 pass the rating gate

## Part A log (2026-10-13)
- What: lead format + merge; Bandcamp Daily column scraper; reddit gem-thread filter; sideman trails; affinity math extracted from build_recommendations into affinity_parts and reused by order_picks; era assignment.
- Live results: Bandcamp Daily 80 articles, 1047 album leads, 0 skipped (2017-2026; 2018 and 2019 thin, 10 and 11 leads, likely older slugs outside the matcher; not widened without a verified slug). Reddit: 1 gem thread, 118 album leads. Sideman: owned albums by top-100 artists = 420; valid numbers in run 3 below.
- Why: review fixes beyond the plan text: Bandcamp pagination ends on HTTP 404 (live at page 5) and malformed or None player entries skip only the bad player; sideman appearances dedupe on Discogs release id (7 edition pairs such as Kind Of Blue + Legacy Edition would otherwise fake the two-owned-albums threshold); empty normalized titles (CJK) are unresolved rather than matched to the first search hit.
- Why: sideman live run deferred until the Fatback harvest exits; both share one Discogs token and 60 requests/minute.
- Next: Part B (site parameter for harvest/score, jazz harvest, jazz calibration), after the Fatback session commits its Phase 2.

## Sideman run 1 (2026-10-13, invalid)
- What: started 00:46 after Fatback harvest pid 14804 exited; a second Fatback harvest (pid 39157) started 00:48 on the same Discogs token. 406 of 429 API calls returned HTTP 429. Owned 420, unresolved 414, players 3, leads 0, failed paging 3. leads.json rewritten with 1163 merged leads (bandcamp 1047, reddit 118, sideman 0).
- Why invalid: the shared request helper retries a 429 once; a failed album lookup counts as unresolved, the same as a genuine miss. Failed responses are not cached, so a rerun refetches only the failures.
- Next: rerun sideman + leads after pid 39157 exits (queued in background); log run 2 counts here and treat them as the sideman numbers.

## Sideman run 2 (2026-10-13, invalid)
- What: started 01:04:29; Fatback `scripts.gems.score` (same Discogs token) started the same minute. 395 of 423 API calls returned HTTP 429. Owned 420, unresolved 404, players 7, leads 8, failed paging 6. leads.json now 1169 merged (bandcamp 1047, reddit 118, sideman 8; evidence sideman 7).
- Why invalid: the wait condition checked only for the Fatback harvest, not score.
- Next: run 3 waits until no `scripts.gems.*` / `scripts.recs.*` job is running for two consecutive checks.

## Sideman run 3 (2026-10-13, valid)
- What: queued run 3 died in a power outage before starting; rerun at 10:57 with Discogs quota at 60/60 and no Fatback Discogs job running (only `scripts.gems.spotify`, which calls Spotify). 0 HTTP 429. 1238 API calls, 191 cache hits.
- Counts: owned 420, unresolved 160, players on >= 2 owned albums 150, sideman leads 2112, failed paging 0.
- Merged: leads.json 3108 (bandcamp 1047, reddit 118, sideman 2112 before cross-source dedupe); evidence by source bandcamp_daily 1046, sideman 1960, reddit_gem 118.
- Next: Part B, gated on the Fatback `scripts/gems/score.py` commit on main.

## Part B log (2026-10-13)
- What (B1): rebased feat/jazz-gems onto feat/fatback-gems (Fatback has not merged to main); scripts/gems/sites.py and --site for harvest and score (8e3f19f). Funk regression on a scratch cache: 0 API calls, all four outputs byte-equal to Fatback's. Fatback's files had changed since the plan (hashes 2866ac8, 2aa47b9): its exact label names kept ("Habibi Funk", "Vampi Soul"); its funk-family style set became a per-site field; score also rates every candidate carrying lead evidence; harvest counts every HTTP 429.
- Why: the 45b1c99 change to the shared request helper only stops on Retry-After over 300 s (Spotify's multi-hour bans). A Discogs 429 is still retried once, so the sideman 429 problem is not fixed in code; avoiding concurrent Discogs jobs is what prevents it.
- What (B2): jazz harvest run 1 11:40-17:10, run 2 after the label fix until 18:01. All 13 styles returned results (Hard Bop 1212, Post Bop 1289, Modal 591, Free Jazz 1019, Avant-garde Jazz 464, Soul-Jazz 1920, Cool Jazz 724, Bop 3043, Fusion 1984, Contemporary Jazz 1906, Latin Jazz 842, Free Improvisation 412, Big Band 972). Labels: "Enja" matched a 102-release side entity and "Riverside" matched "Riverside (2)" (8 titles); corrected to "Enja Records" (#32614) and "Riverside Records" (#34094) in 12f37d5. "Tribe" matched "Tribe (3)" (#100848), the Detroit label (Ranelin, Harrison, Belgrave). Result: 10,928 candidates; by source style 16,074, label 3,097, lead 737; 0 HTTP 429.
- Leads (3,108): already in the pool 629, newly resolved 108, under 500 owners 703, not genre Jazz 11, unresolved 1,657. Unresolved, from cached searches: Bandcamp releases with no Discogs master 662; sideman singles and compilations 580 (correctly excluded); masters without an Album/LP format tag (CD-only, DVD) 172; leader-name mismatch 161 (e.g. "Art Blakey" vs "Art Blakey & The Jazz Messengers"); other no results 80. The shared exact-name match is unchanged because loosening it would change funk output.
- What (B3): calibration run 1 hit a DNS outage (77 failed searches) and was rerun. Clean run: canon resolved 796/1000; owners min 3, p5 66, p10 122, p20 259, p25 368, median 1,376, max 308,420. Cutoff fixed at 122, 79 canon albums under it (9.9%). Owner band [500, 122) is empty: 0 rated, 0 passing.
- Why stopped: 30.5% of the resolved canon has fewer than 500 owners (16.1% of pre-1990 canon), so the 10%-of-canon rule and the 500-owner floor cannot both hold for jazz. 54 of the 79 albums under the cutoff are from 1990 or later; others are CD-era compilation titles in albums.json (Art Tatum "Swings" 2002, Benny Goodman "The King Swings" 1993). Fatback for comparison: cutoff 2,020, band 5,152, 2,051 rated, 1,513 passing.

| Cutoff | Canon under it | Band (500 to cutoff) |
|---|---|---|
| 122 | 9.9% | 0 |
| 1,000 | 44.2% | 4,605 |
| 1,500 | 51.9% | 6,509 |
| 2,000 | 55.9% | 7,548 |
| 3,000 | 61.3% | 8,649 |

- Next: Joseph decides the jazz cutoff rule; then rerun score (the rating calls are new: about 2 per rated candidate).
- Decision (Joseph, 2026-10-14): the jazz cutoff is fixed at 1,000 owners, band [500, 1000). The 10%-of-canon rule is dropped for jazz; funk keeps calibration. Spec success criterion 2 amended (5cc8fe1); `Site.fixed_cutoff` added (35c2857).
- What (B3 run 3, 2026-10-14 15:36-17:07): canon resolved 796/1000, median 1,369.5 owners; 352 canon albums (44.2%) under 1,000. Band 4,605; rated 2,208 (1,028 from 1995 on, plus every lead-sourced candidate), 0 errors; 1,352 pass the rating gate, 102 of them lead-sourced. Passing median: 706 owners, rating 4.52. 3,620 API calls, 0 HTTP 429.
- Passing by decade: 1950s 34, 1960s 164, 1970s 470, 1980s 124, 1990s 88, 2000s 132, 2010s 166, 2020s 172, no year 2 (Sun Ra "Horizon", Julius Hemphill "Raw Materials And Residuals"). By search country: US 601, Germany 174, UK 108, France 78, Japan 77, Europe 69, Italy 33, Worldwide 32, Poland 22, Brazil 20, Norway 16, Denmark 13, Finland 10, Netherlands 10.
- Why: 1,352 is well over the 300 floor, so Part C has room for the Spotify, ownership and per-artist filters. The two masters with no year need the year from their main release in Part C, or they are dropped.
- Next: Part C (Spotify TW check, shortlist, verification, writing). Gate met: feat/fatback-gems c2575ec (Phase 6) is already the base of feat/jazz-gems.

## Part C log (2026-10-14)
- What (gate): Fatback's committed pipeline runs shortlist, then verification, then the Spotify check on the verified pool only (73b1bae), because Spotify bans the whole developer account for 12-24 hours after a few hundred fast searches. The plan had Spotify first. The account is banned until about 01:32 CST 2026-10-15, so jazz follows the committed order.
- What (C1): `--site` on every shared stage jazz runs (Spotify, batches, quote check, usable facts, anchor links, anchor notes, Discogs covers and tracklists), outputs under `scripts/gems/out/jazz/` (2bb00ab). Funk regression with the network blocked: every output byte-equal to Fatback's files, 0 API calls.
- What (C2): `scripts/gems/jazz/shortlist.py` (acffcd2): 1,352 eligible, 400 shortlisted in taste order from 301 artists, at most 3 each, 0 singles, EPs, compilations or non-Jazz masters. The ownership filter drops nothing: the 68 owned albums in the candidate pool all have more than 1,000 owners (Kind Of Blue 308,420), so the owner band already excludes them.
- What (C3): 16 batches of 25, one Sonnet worker each, rules in `scripts/gems/prompts/verify_jazz.md`. First pass: ok 374, unsourced 15, reject 11. The 15 unsourced were cases where the shared web-search allowance ran out mid-run; a retry once search returned made all 15 ok. Rejects: compilations or later assemblies (Coltrane "Living Space", Mingus "Shadows", Dolphy "Vintage Dolphy", Barney Kessel "Blue Soul", a two-session Sonny Clark LP) and records outside jazz (Latin Playboys, Shining, Ryusenkei, Haruko, Junko Ohashi, Stelvio Cipriani's "Tentacles" score).
- Quote check against the raw page text: 1,909 facts, 1,725 verbatim, 9 near, 165 Discogs credit lines, 10 on unreachable pages, 0 missing. Second pass over all 389 ok albums: pass 348, fix 40, fail 1 (Esther Marrow, source page unreachable). Most fixes are a release year that the cited page gives differently (often the recording year was used) or a claim that says more than its quote.
- Fit and thin screen (Fatback's rule): 45 excluded, 43 because no fact that passed both checks describes the music (only dates, labels and personnel), 2 because the facts place them outside jazz (Quincy Jones "In Cold Blood", Nancy Wilson "Life, Love And Harmony").
- Anchor links: 347 of 400 shortlisted albums share a credited player with at least one of 726 canon albums (Discogs credits, 0 HTTP 429).
- Pool for Spotify: 340 albums meet every pick condition except the Spotify link (1950s 19, 1960s 47, 1970s 85, 1980s 27, 1990s 31, 2000s 37, 2010s 40, 2020s 54).
- Why: verification and the screens cost no Spotify searches, so they ran during the ban; the Spotify check then covers only the 340.
- Next: Spotify check at 01:40 CST 2026-10-15 (background job, 2 s pacing, probe first), then the pick, album texts, anchor notes, pack writing, covers and the spot-check.

## Open
- Reddit gem threads: only 1 of 383 cached threads matches; spec keeps reddit cache-only.
- Parts C-D gates met: Fatback Phase 6 committed on feat/fatback-gems c2575ec (not merged to main).
- Do not edit `scripts/gems/` or shared site files while the Fatback session is mid-phase.
