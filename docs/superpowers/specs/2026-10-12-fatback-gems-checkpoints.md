# Fatback Hidden Gems -- Cross-Session Checkpoints

> For multi-session work. After each phase, the agent writes the next resume prompt, copies it silently with pbcopy, and appends it here. After /clear, paste the clipboard into a new session to continue.
>
> Rules: append only, never edit past prompts. Every prompt is self-contained (a new session sees only CLAUDE.md plus the pasted prompt).

## Status

- **Phase 0 -- Research and plan**: done (2026-10-12), plan approved
- **Phase 1 -- Harvest and score**: done (2026-10-13), cutoff 2,020 owners, 1,105 pass rating
- **Phase 2 -- Spotify check and shortlist**: not started
- **Phase 3 -- Per-album verification**: not started
- **Phase 4 -- Final pick, anchors, writing**: not started
- **Phase 5 -- Covers and tracklists**: not started
- **Phase 6 -- Site changes, verification, deploy**: not started

## Cross-cutting contracts (shared by every session)

- **Project root**: `/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends`
- **Read order** at session start: CLAUDE.md -> `docs/superpowers/specs/2026-10-12-fatback-gems-design.md` (the phase's section) -> `2026-10-12-fatback-gems-progress.md` -> outputs of the prior phase
- **Pipeline home**: `scripts/gems/`, HTTP through `scripts/recs/common.py` cached helper; keys in `.env` (`DISCOGS_TOKEN`, `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `LASTFM_API_KEY`)
- **Gem definition**: design doc section "Gem definition"; owner-count cutoff fixed in Phase 1 and recorded in progress.md
- **Zero-hallucination**: every gem needs a Discogs release URL plus one written source; no claim in published text that the facts file does not support
- **Jazz site untouched** except the shared `referencePages` flag (jazz = true)

---

## Phase 1 Resume Prompt

(2026-10-12, generated after plan approval)

```
Continue Phase 1 of Fatback Hidden Gems: harvest candidates and score them.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends

Status: Phase 0 (research and plan) done 2026-10-12, plan approved by Joseph. Design: docs/superpowers/specs/2026-10-12-fatback-gems-design.md. Progress log: docs/superpowers/specs/2026-10-12-fatback-gems-progress.md. Checkpoints: docs/superpowers/specs/2026-10-12-fatback-gems-checkpoints.md.

Before starting:
1. Read CLAUDE.md, the design doc (sections Gem definition, Candidate sources, Pipeline), the progress log.
2. Read scripts/recs/common.py (cached HTTP helper) and scripts/recs/fetch_discogs.py (label resolution, release parsing) to reuse.

Goal:
- scripts/gems/ stage 1: harvest candidates from reissue-label catalogs, anchor session-player credits, and (if usable) Discogs style search. Print per-source counts and each label's matched Discogs entity.
- stage 2: trace each candidate to its Discogs master, sum owners/wants across all versions, take main-release rating and vote count. Run the same scoring on the 200 current funk albums (src/sites/funk/data/albums.json) as the anchor calibration; fix the owner cutoff so at most 10% of anchors fall under it (start 6000).
- Exclude various-artists compilations and best-ofs.

Conventions: cross-cutting contracts in the checkpoints file. Discogs 1.1s spacing, everything disk-cached.

Output: scripts/gems/cache/candidates.json, scripts/gems/cache/scored.json, calibration report printed and summarized in progress.md.

When done: log the phase in progress.md (what/why/next), update checkpoints status, write the Phase 2 resume prompt, pbcopy it, append it to the checkpoints file; recommend /clear only if context is worth shedding.
```

---

## Phase 2 Resume Prompt

(2026-10-13, generated after Phase 1)

```
Continue Phase 2 of Fatback Hidden Gems: Spotify check and shortlist.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends

Status: Phase 0 plan approved 2026-10-12. Phase 1 done 2026-10-13: scripts/gems/harvest.py and scripts/gems/score.py; scripts/gems/cache/scored.json holds 1,263 rated candidates, 1,105 with passes_rating true; owner cutoff 2,020 (cache/anchors.json). Design: docs/superpowers/specs/2026-10-12-fatback-gems-design.md. Progress log (read Phase 1 log first): docs/superpowers/specs/2026-10-12-fatback-gems-progress.md. Checkpoints: docs/superpowers/specs/2026-10-12-fatback-gems-checkpoints.md.

Before starting:
1. Read CLAUDE.md, the design doc (Gem definition item 3, Pipeline stages 3-4), progress log Phase 1.
2. Read scripts/fetch_funk_spotify.py for the existing Spotify match audit (title token equality, roman numerals, live/remix/deluxe suffix checks, year sanity).

Goal:
- scripts/gems/spotify.py: for every passing candidate, find a direct Spotify album link in market TW using that audit; looser retry queries before rejecting. Output cache/spotify.json with every rejection and its reason.
- scripts/gems/shortlist.py: keep candidates with a Spotify match AND at least one funk-family style (Funk, Jazz-Funk, Soul-Jazz, Afrobeat, Boogaloo, Samba Soul, Bayou Funk, P.Funk, Boogie). Produce out/shortlist.json (~250) with a spread report: region, decade, style. 1970s dominate the pool (761/1,105), and 2000+ is thin (29); reserve room for modern records rather than cutting by rating alone.

Conventions: cross-cutting contracts in the checkpoints file. A parallel jazz-gems session shares DISCOGS_TOKEN; Spotify is not shared.

When done: log the phase in progress.md (what/why/next), update checkpoints status, write the Phase 3 resume prompt, pbcopy it, append it to the checkpoints file; recommend /clear only if context is worth shedding.
```
