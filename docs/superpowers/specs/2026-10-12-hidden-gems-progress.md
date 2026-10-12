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
- [ ] Revision 2 reviewed together with plan
- [ ] Implementation plan (writing-plans)

## Open
- Do not edit `scripts/gems/` or shared site files while the Fatback session is mid-phase.
