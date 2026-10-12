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

## Steps
- [x] Brainstorm, design approved
- [x] Spec written
- [ ] Spec reviewed by Joseph
- [ ] Implementation plan (writing-plans)

## Open
- Verify `/masters/{id}/versions` returns per-version community stats (first plan step).
