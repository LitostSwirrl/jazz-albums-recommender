# Fatback Hidden Gems -- Cross-Session Checkpoints

> For multi-session work. After each phase, the agent writes the next resume prompt, copies it silently with pbcopy, and appends it here. After /clear, paste the clipboard into a new session to continue.
>
> Rules: append only, never edit past prompts. Every prompt is self-contained (a new session sees only CLAUDE.md plus the pasted prompt).

## Status

- **Phase 0 -- Research and plan**: done (2026-10-12), plan approved
- **Phase 1 -- Harvest and score**: done (2026-10-13), cutoff 2,020 owners, 1,105 pass rating
- **Phase 2 -- Spotify check and shortlist**: shortlist done (provisional 340 + instrumental top-up 150); Spotify rerun pending (blocked until ~23:29 2026-10-13; scheduled job probes at 23:40)
- **Phase 3 -- Per-album verification**: done (2026-10-13), 487 albums: ok 450, unsourced 12, reject 25; second pass pass 406, fix 43, fail 1
- **Phase 4 -- Final pick, anchors, writing**: next (after the Spotify rerun)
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

---

## Phase 3 (round 2) Resume Prompt

(2026-10-13 11:46, generated after the Phase 3 first pass)

```
Continue Phase 3 (round 2) of Fatback Hidden Gems: finish the Spotify check, verify the instrumental top-up and retries, run the second pass.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (branch feat/fatback-gems)

Status: plan approved 2026-10-12 (approval covers deploy). Phase 1 done. Phase 2: provisional shortlist scripts/gems/out/shortlist_provisional.json (340, region/decade quotas) and instrumental top-up scripts/gems/out/shortlist_topup.json (150, jazz/library + no vocal credit). Spotify check NOT done: Spotify blocked the developer account until about 23:29 CST 2026-10-13 (429, Retry-After 44,639 s; a second app is blocked too). Phase 3 first pass: 335 facts files in scripts/gems/out/facts/ (ok 285, unsourced 30, reject 20); raw-page quote check scripts/gems/out/quote_check.json (1,538/1,542 verbatim); second pass done only for batch 01. Instrumental share among ok is 26% (target at least ~64% instrumental or instrumental-led); the top-up exists to close that. Full detail: docs/superpowers/specs/2026-10-12-fatback-gems-progress.md (read the Phase 2 and Phase 3 logs). Checkpoints: docs/superpowers/specs/2026-10-12-fatback-gems-checkpoints.md.

Before starting:
1. Read CLAUDE.md, progress.md Phase 2 and Phase 3 logs, scripts/gems/prompts/verify.md and check.md, scripts/gems/batches.py, scripts/gems/quotes.py.
2. WebSearch cap: about 200 calls per session, shared with all subagents (docs: https://code.claude.com/docs/en/tools-reference#session-search-limit). Round 2 has ~185 albums, so launch verification in two waves and watch for budget exhaustion; albums that run out get no file or "unsourced", and a later rerun picks them up.

Goal, in order:
1. Spotify. A job from the previous session may run it at 23:40; first check `pgrep -fl scripts.gems.spotify` and scripts/gems/cache/spotify.log so you never run two at once. If scripts/gems/cache/spotify.json does not exist yet and the time is past 23:30 CST 2026-10-13, probe one search; on HTTP 200 run `python3 -u -m scripts.gems.spotify < /dev/null > scripts/gems/cache/spotify.log 2>&1` in the background (0.5 s pacing; the helper raises RateLimitBan instead of sleeping on long Retry-After). If still blocked, continue with steps 2-4 and come back to it. Spot-check loose matches and a sample of rejections.
2. Round 2 first pass. Record the 30 unsourced master ids in progress.md, delete those facts files, write scripts/gems/out/round2.json = shortlist_provisional.json + shortlist_topup.json (dedupe by master_id), run `python3 -m scripts.gems.batches --list round2.json` (it skips albums with a facts file, so expect ~185 albums). Fan out Sonnet workers (Agent tool, subagent_type general-purpose, model sonnet, background), one per batch, each told: follow scripts/gems/prompts/verify.md, batch file path, WRITE files and do not plan, touch only scripts/gems/out/facts/. Then `python3 -m scripts.gems.quotes`.
3. Second pass for every ok album without a .check.json (batches 02-14 of round 1 plus round 2): Sonnet workers following scripts/gems/prompts/check.md, about 25 master ids each. This pass needs page fetches, not WebSearch.
4. Report: status counts; vocal balance among ok; among ok AND Spotify-matched (if Spotify done): count by region (use origin_country), decade, and instrumental share. State whether a final 150 with at least ~64% instrumental-or-led and a real global spread is reachable, counting "unknown" vocal as not instrumental.

Conventions: cross-cutting contracts in the checkpoints file. Facts used in published text must pass both the quote check and the second pass. Weak funk-fit flags in notes are for Phase 4 to weigh, not to delete now.

When done: log the phase in progress.md (what/why/next), update checkpoints status, commit (Conventional Commits; never stage Header.tsx, src/sites/*/config.ts, src/types/site.ts or .codex/), write the Phase 4 resume prompt (final pick of ~150, anchors, writing), pbcopy it, append it to the checkpoints file; recommend /clear only if context is worth shedding.
```
