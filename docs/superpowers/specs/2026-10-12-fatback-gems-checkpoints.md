# Fatback Hidden Gems -- Cross-Session Checkpoints

> For multi-session work. After each phase, the agent writes the next resume prompt, copies it silently with pbcopy, and appends it here. After /clear, paste the clipboard into a new session to continue.
>
> Rules: append only, never edit past prompts. Every prompt is self-contained (a new session sees only CLAUDE.md plus the pasted prompt).

## Status

- **Phase 0 -- Research and plan**: done (2026-10-12), plan approved
- **Phase 1 -- Harvest and score**: done (2026-10-13), cutoff 2,020 owners, 1,105 pass rating
- **Phase 2 -- Spotify check and shortlist**: done (2026-10-14): Spotify settled from cached API responses plus open.spotify.com web search (API ban), 333 matched
- **Phase 3 -- Per-album verification**: done (2026-10-13), 487 albums: ok 450, unsourced 12, reject 25; second pass pass 406, fix 43, fail 1
- **Phase 4 -- Final pick, anchors, writing**: done (2026-10-14): 130 picks at 64% instrumental-or-led (Joseph's choice over 150 at 55%), texts and anchor notes in the funk pack, builds green
- **Phase 5 -- Covers and tracklists**: done (2026-10-14): 130/130 covers self-hosted (91 Cover Art Archive, 39 Discogs; reissue-art year rule), 130/130 tracklists (99 MusicBrainz, 31 Discogs), Resavoir master corrected to 1584412
- **Phase 6 -- Site changes, verification, deploy**: done (2026-10-14): referencePages flag, picks-only browsing, If You Know block, region filter, 8 gem shelves, 5 anchor-led paths, copy and sitemap; deployed to https://fatback-funk.web.app (commit 62f1589). Project complete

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

## Phase 4 Resume Prompt

(2026-10-13 12:44, generated after Phase 3 round 2)

```
Continue Phase 4 of Fatback Hidden Gems: finish the Spotify check, pick the final ~150, link anchors, write the recommendation text.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (branch feat/fatback-gems)

Status: plan approved 2026-10-12 (approval covers deploy). Phases 1 and 3 done. Phase 3 result: 487 albums in scripts/gems/out/round2.json, facts files in scripts/gems/out/facts/ (ok 450, unsourced 12, reject 25), raw-page quote check in scripts/gems/out/quote_check.json, independent second pass in scripts/gems/out/facts/<id>.check.json for every ok album (pass 406, fix 43, fail 1). `python3 -m scripts.gems.report` prints the balance. Among the 450 ok: instrumental-or-led 185 (41%) on first-pass labels, 76 (17%) with the vocal balance confirmed by the second pass; instrumental-or-led by region: North America 91, Europe 67, Latin America 11, Asia 11, Africa 2. Spotify check NOT done: the account was blocked until about 23:29 CST 2026-10-13; a background job from a previous session probes at 23:40 and runs `scripts.gems.spotify` only on HTTP 200 (writes scripts/gems/cache/spotify.json and spotify.log). Full detail: docs/superpowers/specs/2026-10-12-fatback-gems-progress.md (read the Phase 3 and Phase 3 round 2 logs). Design: docs/superpowers/specs/2026-10-12-fatback-gems-design.md (Goal, Rulings, Gem definition, Pipeline stage 6, Data model). Checkpoints: docs/superpowers/specs/2026-10-12-fatback-gems-checkpoints.md.

Before starting:
1. Read CLAUDE.md, the design doc sections above, progress.md Phase 3 and round 2 logs, scripts/gems/report.py, scripts/gems/shortlist.py (region map, two-per-artist cap), and the current funk data shape: src/sites/funk/data/albums.json and albumsDetail.json (one record each), src/types/ for the Album types, scripts/validate_site_pack.mjs.
2. Context budget: writing ~150 texts in the main loop is large. Checkpoint mid-phase (progress.md + a "stopped partway at X" resume prompt) if context passes ~60%.

Goal, in order:
1. Spotify. If scripts/gems/cache/spotify.json is missing: check `pgrep -fl scripts.gems.spotify` and scripts/gems/cache/spotify.log (never run two at once); if nothing is running and it is past 23:30 CST 2026-10-13, probe one search and on HTTP 200 run `python3 -u -m scripts.gems.spotify < /dev/null > scripts/gems/cache/spotify.log 2>&1` in the background. spotify.py checks only `passes_rating` candidates in cache/scored.json: confirm every round2.json master id got a match or a rejection, and name any that did not. Spot-check every `score: "loose"` match and a sample of 15 rejections by opening the Spotify URL or search; log the result. Then rerun `python3 -m scripts.gems.report`.
2. Eligible pool: status ok, second-pass verdict pass or fix, Spotify matched, is_original_album true. Exclude 734820 (fail) and 787820 (sources not about this record). Resolve or drop the field contradictions listed in the round 2 log before an album is picked.
3. Final pick of ~150 into scripts/gems/out/picks.json (one entry per pick: master_id, region, decade, vocal_balance, reason for inclusion), built by a script (scripts/gems/pick.py) for the counting and quotas, with funk-fit judgment made in the main loop from each file's notes. Rules: at least ~64% instrumental-or-led on first-pass vocal labels ("unknown" counts as not), the same kind of worker tag the 2026-08 catalog figure used; Joseph can override this standard. Global spread: aim for about a third outside North America and Europe (Africa, Latin America & Caribbean, Asia & Middle East each represented, about 12-20 each), spending most of the vocal slots there; every decade from the 1960s present; two per artist at most. Drop clear non-funk flagged in notes (house, rap, turntablism, soft rock, city pop, spiritual jazz or hard bop without a funk element) unless a fetched source ties the record to funk. Print the spread report.
4. Anchors: 1-2 per pick from the 200 canonical albums (src/sites/funk/data/albums.json; Discogs credits for anchors in scripts/gems/cache/anchors.json, for picks in round2.json). Each anchor note is one sentence on a sourced connection: shared player or producer (Discogs credits, cite the release URL), same label and scene, or influence documented in a facts file. No connection without a source; a pick with no sourced anchor gets none.
5. Writing, in the main loop (published prose, never delegated): recommendation text per pick, plain English matching the existing funk album copy, using only facts whose quote is verbatim/near in quote_check.json AND whose second-pass result is pass. Write a small helper that prints the usable facts per album so the full files never enter context. No claim beyond the fact; no takeaway sentences.
6. Data: add tier ("pick" | "anchor"), country, and anchors [{id, note}] per the design doc's Data model, picks into albums.json/albumsDetail.json; all 200 current albums become tier "anchor". Extend scripts/validate_site_pack.mjs (tier, anchor ids exist and are anchors, every pick has a Spotify URL); `npm run build:funk` and `npm run build:jazz` green.

Conventions: cross-cutting contracts in the checkpoints file. Facts in published text must pass both checks. Covers and tracklists are Phase 5; site changes are Phase 6.

When done: log the phase in progress.md (what/why/next), update checkpoints status, commit (Conventional Commits; never stage Header.tsx, src/sites/*/config.ts, src/types/site.ts or .codex/), write the Phase 5 resume prompt (covers and tracklists for the picks), pbcopy it, append it to the checkpoints file; recommend /clear only if context is worth shedding.
```

**Correction to the Phase 4 prompt above** (2026-10-13): goal 4 says anchor credits are in `scripts/gems/cache/anchors.json`. They are not: that file maps each anchor's catalog id to its Discogs `master_id` only. The session must fetch the anchors' main-release credits through the cached helper in `scripts/recs/common.py` (DISCOGS_TOKEN, 1.5 s pacing as in `harvest.py`). Pick credits are in `round2.json`. The clipboard copy carries this fix.

**Second correction to the Phase 4 prompt** (2026-10-14 01:55): the 23:40 job crashed, and the manual run at 01:38 got a new ~24 h ban. In the prompt's Status and goal 1, read: the Spotify account is banned until about 01:38 CST 2026-10-15. Run only `python3 -u -m scripts.gems.spotify --list round2.json` (2 s pacing, at most ~233 new searches), never the unrestricted check, and only after 01:40 CST 2026-10-15. A background job may already have run it at 01:50 that day; check spotify.log first. The clipboard copy carries both corrections.

## Phase 4 (part 2) Resume Prompt

(2026-10-14 13:37, generated after Phase 4 part 1)

```
Continue Phase 4 (part 2) of Fatback Hidden Gems: apply the final Spotify result, finish the pick, texts, anchors and site data.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (branch feat/fatback-gems)

Status: plan approved 2026-10-12 (approval covers deploy). Phases 1 and 3 done. Phase 4 part 1 done on 2026-10-14 with Spotify known for 404 of 487 albums (from cache): exclusions with reasons in scripts/gems/out/exclusions.json (fit, thin, not original, second-pass fail), field fixes in out/field_resolutions.json, scripts/gems/pick.py -> out/picks.json (108 picks, 61% instrumental-or-led; North America 35, Europe 32, Africa 17, Latin America 16, Asia 6), texts in out/texts.json ({master_id: {text, facts}}), anchor notes from scripts/gems/anchor_notes.py -> out/anchor_notes.json, scripts/gems/integrate.py writes picks into src/sites/funk/data/albums.json and albumsDetail.json, validator extended, typecheck/lint/both builds green. Spotify: account banned until about 01:38 CST 2026-10-15; a background job from the previous session runs `python3 -u -m scripts.gems.spotify --list round2.json` at 01:50 CST 2026-10-15 if the probe returns 200 (writes scripts/gems/cache/spotify.json and spotify.log; 2 s pacing, at most ~233 new searches). Full detail: docs/superpowers/specs/2026-10-12-fatback-gems-progress.md (Phase 4 log). Checkpoints: docs/superpowers/specs/2026-10-12-fatback-gems-checkpoints.md.

Before starting:
1. Read CLAUDE.md, the progress.md Phase 4 log, scripts/gems/pick.py, usable.py, anchor_notes.py, integrate.py, and the first 10 entries of out/texts.json as the style reference.
2. The fit/thin rule and the writing rules are in the Phase 4 log; apply them unchanged.

Goal, in order:
1. Spotify. If scripts/gems/cache/spotify.json is missing: check `pgrep -fl "^[^ ]*python[0-9.]* -u -m scripts[.]gems[.]spotify"` and spotify.log; if nothing ran and it is past 01:40 CST 2026-10-15, probe one search and on 200 run the restricted command above in the background. Never run the unrestricted check. When it exists: confirm all 487 round2 ids are matched or rejected; review by eye every loose or below-1.0 match among eligible albums (artist, title, release date from the cached search responses; web pages render in JavaScript) and a sample of 15 rejections; log results.
2. `python3 -m scripts.gems.pick` (default reads cache/spotify.json). For every new pick: run `python3 -m scripts.gems.usable <ids>`, apply the fit/thin rule (add drops to exclusions.json with reasons), write the text in the main loop from usable facts only, then check every sentence against its facts (instruments, roles, nationalities and "first/only" claims are the usual overreach). Re-pick until stable.
3. Report the final size and shares to Joseph and ask the one open decision before writing more: the 64% instrumental-or-led target versus list size (state what each option gives; the known pool alone gave 108 at 61%).
4. `python3 -m scripts.gems.anchor_notes`, `python3 -m scripts.gems.integrate`, `node scripts/validate_site_pack.mjs funk` and jazz, `npm run typecheck`, `npm run lint`, `npm run build:funk`, `npm run build:jazz`.

Conventions: cross-cutting contracts in the checkpoints file. Facts in published text must pass both checks (usable.py prints only those). Covers and tracklists are Phase 5; site changes (referencePages flag, gem page, shelves, paths) are Phase 6.

When done: log the phase in progress.md (what/why/next), update checkpoints status, commit (Conventional Commits; never stage Header.tsx, src/sites/*/config.ts, src/types/site.ts or .codex/), write the Phase 5 resume prompt (covers and tracklists for the picks: reuse resolve_cover_urls.py, fetch_covers.py --site funk, fetch_funk_tracklists.py), pbcopy it, append it to the checkpoints file; recommend /clear only if context is worth shedding.
```

## Phase 5 Resume Prompt

(2026-10-14 14:10, generated after Phase 4)

```
Continue Phase 5 of Fatback Hidden Gems: covers and tracklists for the 130 picks.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (branch feat/fatback-gems)

Status: plan approved 2026-10-12 (approval covers deploy). Phases 1-4 done. The funk pack (src/sites/funk/data/albums.json) now holds 200 albums with tier "anchor" and 130 with tier "pick" (each pick has country, spotifyUrl, youtubeUrl, discogsMasterId, albumDNA text, anchors [{id, note}]); albumsDetail.json has an empty {} entry per pick. Picks have no coverUrl, no coverManifest entry and no keyTracks yet. Pipeline: scripts/gems/ (integrate.py rewrites the picks from scripts/gems/out/; rerunning it replaces pick entries, so any cover or tracklist data must live where integrate.py keeps it, or be applied after it). Full detail: docs/superpowers/specs/2026-10-12-fatback-gems-progress.md (Phase 4 log, last entries). Design: docs/superpowers/specs/2026-10-12-fatback-gems-design.md (Pipeline stage 7). Checkpoints: docs/superpowers/specs/2026-10-12-fatback-gems-checkpoints.md.

Before starting:
1. Read CLAUDE.md, the design doc's stage 7 row, the last two Phase 4 log entries, scripts/gems/integrate.py, and the existing scripts scripts/resolve_cover_urls.py, scripts/fetch_covers.py, scripts/fetch_funk_tracklists.py (what they read and write, how they pick albums, whether they key on album id).
2. Spotify's developer API was banned on this account until about 01:38 CST 2026-10-15 (two bans: ~12 h, then ~24 h). If any step would call the Spotify API, pace at 2 s or slower, probe one call first, and stop on a long Retry-After. MusicBrainz needs 1 request per second and a User-Agent.

Goal, in order:
1. Decide how covers and tracklists survive integrate.py reruns (e.g. integrate.py reads coverManifest/tracklists if present, or the cover/tracklist step runs after it), choosing the smaller change.
2. Covers: resolve and self-host covers for the 130 picks with the existing scripts (coverManifest.json maps album id to /covers/*.webp in src/sites/funk/public/covers/). Report counts and name every pick without a cover.
3. Tracklists: fetch full tracklists for the picks (MusicBrainz via fetch_funk_tracklists.py, which keys on the funk albums file) and fill keyTracks in albumsDetail.json as the existing albums do. Report counts and name the gaps.
4. Spot-check 10 covers by eye (cover matches the album, not a reissue with different art when the original exists) and 10 tracklists against the Discogs master.
5. Validator, typecheck, lint, build:funk, build:jazz green.

Conventions: cross-cutting contracts in the checkpoints file. Jazz site untouched. Site changes (referencePages flag, gem page with "If you know" anchors block, shelves, paths, region filter) are Phase 6.

When done: log the phase in progress.md (what/why/next), update checkpoints status, commit (Conventional Commits; never stage Header.tsx, src/sites/*/config.ts, src/types/site.ts or .codex/), write the Phase 6 resume prompt (site changes, verification gate and deploy per the design doc), pbcopy it, append it to the checkpoints file; recommend /clear only if context is worth shedding.
```

---

## Phase 6 Resume Prompt

(2026-10-14, generated after Phase 5)

```
Continue Phase 6 of Fatback Hidden Gems: site changes, verification gate, deploy.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (branch feat/fatback-gems)

Status: plan approved 2026-10-12 (approval covers deploy). Phases 1-5 done. The funk pack holds 200 albums with tier "anchor" and 130 with tier "pick"; every pick has country, spotifyUrl, youtubeUrl, discogsMasterId, albumDNA, anchors [{id, note}] (39 picks have notes, 91 have none), a self-hosted cover (coverManifest.json, src/sites/funk/public/covers/) and keyTracks in albumsDetail.json. Data pipeline: scripts/gems/ (stage 7 rerun order in the Phase 5 log). Full detail: docs/superpowers/specs/2026-10-12-fatback-gems-progress.md (Phase 5 log). Design: docs/superpowers/specs/2026-10-12-fatback-gems-design.md (sections "Site changes (Fatback only)", "Verification gate before deploy", "Data model"). Checkpoints: docs/superpowers/specs/2026-10-12-fatback-gems-checkpoints.md.

Uncommitted work that is not yours: src/components/layout/Header.tsx, src/sites/funk/config.ts, src/sites/jazz/config.ts and src/types/site.ts carry an in-progress "sisterSite" link feature (SisterSite interface, sisterSite field, a Header link), plus an untracked .codex/. Phase 6 must edit site.ts and both config.ts files (referencePages flag, copy), and `npm run deploy:funk` builds from the working tree, so it would ship sisterSite too. Ask Joseph once, before editing: commit sisterSite first, stash it for the deploy, or ship it. Until he answers, never stage those hunks; stage only your own (write your hunks to a patch and `git apply --cached`; interactive `git add -p` is unavailable).

Before starting:
1. Read CLAUDE.md, the design doc sections above, the Phase 5 log, src/types/site.ts, src/sites/funk/config.ts, src/App.tsx (routes), Header.tsx (nav), src/pages/Album.tsx, Albums.tsx, Home.tsx and its home components, src/components/home/DiscoverSection.tsx, src/sites/funk/data/recommendations.json and paths.json (current shape), and scripts/validate_site_pack.mjs.
2. Invoke superpowers:brainstorming only for open UI choices the design leaves open (the "If you know" block layout, the region filter); the rest is specified.

Goal, in order:
1. referencePages flag (jazz true, funk false) in SiteConfig.features: gates Eras, Era, Timeline, Artists, Artist routes, their nav links, and artist links in album pages and cards (artist name becomes plain text). Dropped routes on funk land on the 404.
2. Picks only on Home (hero, Today's Pick, random picker, shelves) and the Albums grid; anchor album pages stay reachable from gem pages.
3. Gem album page: recommendation text (albumDNA), tracklist, streaming links, then an "If you know" block with the anchor covers and their notes; omit the block when a pick has no anchors.
4. Albums page region filter next to the era chips (regions from country; same grouping as scripts/gems/report.py).
5. Shelves (recommendations.json) rebuilt around picks; Paths rewritten as 4-6 gem routes, each starting from an anchor. Every claim in shelf or path copy must come from the picks' texts or facts files (usable.py); write in the main loop. Copy in src/sites/funk/config.ts reframed for recommendations; sitemap regenerated.
6. Polish from the Phase 5 log: String Beat artist name (use a short sourced form), Monochrome's all-caps track titles if the page shows them as shouting.
7. Verification gate: validators, typecheck, lint, build:funk, build:jazz; browser click-through of Fatback in a fresh context (home, albums with filters, a gem page, an anchor page reached from a gem, a path, the 404 for a dropped route; loading, empty and error states) and a jazz regression check (home, albums, artist, eras, timeline unchanged). Then `npm run deploy:funk` (after the sisterSite decision) and a check of the live site at fatback-funk.web.app.

Conventions: cross-cutting contracts in the checkpoints file. Jazz site untouched except the shared referencePages flag. TypeScript strict, interface over type, Tailwind, all UI states handled, no comments in code.

When done: log the phase in progress.md (what/why/next), update checkpoints status, commit (Conventional Commits; only your own hunks), report the live URL and anything skipped; the project is then complete unless Joseph asks for more.
```
