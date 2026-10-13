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
- [ ] Part B: gated on Fatback Phase 2 commit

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

## Open
- Reddit gem threads: only 1 of 383 cached threads matches; spec keeps reddit cache-only.
- Jazz owner cutoff may land low (1000-album canon is broader than Fatback's 200); plan stops and reports if fewer than 300 pass the rating gate.
- Parts B-D gate on Fatback commits (Phase 2, stages 3-5, Phase 6).
- Do not edit `scripts/gems/` or shared site files while the Fatback session is mid-phase.
