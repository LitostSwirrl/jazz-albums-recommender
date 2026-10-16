# Smack Cats Hidden Gems -- Cross-Session Checkpoints

> For multi-session work. After each part, the agent writes the next resume prompt, copies it silently with pbcopy, and appends it here. After /clear, paste the clipboard into a new session to continue.
>
> Rules: append only, never edit past prompts. Every prompt is self-contained (a new session sees only CLAUDE.md plus the pasted prompt).

## Status

- **Part 0 -- Worktree setup**: done (2026-10-12)
- **Part A -- Jazz-only modules**: done (2026-10-13), commits 9d09a31..804539c; sideman live run pending
- **Part B -- Shared harvest and scoring with a site parameter**: done (2026-10-14), commits 6b4e5eb, bb6ff63, 35c2857; jazz cutoff fixed at 1,000 (Joseph's decision); 1,352 pass the rating gate
- **Part C -- Spotify, shortlist, verification, writing**: done (2026-10-15), commits 52b1be5..ff6ba3b; 255 verified picks from 206 artists with Spotify TW links, texts, anchor notes, covers and tracklists in the jazz pack; 40-pick spot-check logged. Jazz validator fails only on paths.json and recommendations.json (Part D replaces them)
- **Part D -- Site changes and deploy**: site changes done (2026-10-16), commits 752f1e5..c4a5020: flags (jazz nav Home, Albums), Albums Picks/All toggle, copy and sitemap, 10 shelves from picks, validator pick checks; builds, typecheck, lint, 512 tests and browser checks green, Fatback matches production. merged to main (fast-forward, pushed) and deployed to https://smack-cats-jazz.web.app on 2026-10-16. Project complete; worktree kept (holds untracked pipeline scratch)

## Cross-cutting contracts (shared by every session)

- **Main checkout**: `/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends` (the Fatback session works here, branch feat/fatback-gems)
- **Worktree**: `/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems`, branch `feat/jazz-gems`. `.env`, `scripts/recs/cache`, `scripts/gems/cache` are symlinks into the main checkout; never `git add` them (excluded in `.git/info/exclude`)
- **Read order** at session start: CLAUDE.md -> spec `docs/superpowers/specs/2026-10-12-hidden-gems-design.md` -> plan `docs/superpowers/plans/2026-10-12-smack-cats-gems.md` (the part's section) -> SDD ledger `.superpowers/sdd/2026-10-12-smack-cats-gems/progress.md` (recovery map: completed tasks are never re-dispatched) -> project log `docs/superpowers/specs/2026-10-12-hidden-gems-progress.md`
- **Execution**: superpowers:subagent-driven-development; Sonnet implementers and task reviewers, final whole-branch review on Opus. The skill's task-brief script only matches numeric headings; extract lettered tasks with the awk in the ledger's pre-flight rulings and append the plan's Global Constraints section
- **Discogs**: one token shared with the Fatback session (60 requests/minute). Never run a Discogs-bound job while `ps aux | grep -E "scripts\.(gems|recs)"` shows a Fatback job
- **Shared files**: never edit `scripts/gems/harvest.py`, `scripts/gems/score.py`, or shared site files while the Fatback session is mid-phase; only inside a gate task after rebasing onto its commit

---

## Part B Resume Prompt

(2026-10-13 11:35, revised: gate on feat/fatback-gems, sideman done)

```
Continue Part B of Smack Cats Hidden Gems: add a site parameter to the shared gems harvest/score, then run the jazz harvest and the jazz owner-cutoff calibration.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems (git worktree, branch feat/jazz-gems). Main checkout: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (the Fatback session works there, on branch feat/fatback-gems).

Status:
- Part A done 2026-10-13, commits 9d09a31..804539c, every task reviewed. Sideman live runs logged in 189fe71 (runs 1-2 rate-limited and invalid, run 3 valid). Lead files in scripts/gems/cache/jazz/: leads_bandcamp.json (1047), leads_reddit.json (118), leads_sideman.json (2112), merged leads.json (3108). Do not rerun sideman. Log: docs/superpowers/specs/2026-10-12-hidden-gems-progress.md.
- scripts/gems/cache in this worktree is a symlink to the main checkout's scripts/gems/cache; jazz output must stay under cache/jazz/ and must not touch Fatback's top-level cache files.
- Fatback committed its gems pipeline on feat/fatback-gems, not main: 45b1c99 "feat(gems): Fatback hidden-gems candidate pipeline" (harvest, score, shortlist, spotify, quotes, batches, plus scripts/recs/common.py). Its Spotify stage is scheduled to rerun around 23:40 on 2026-10-13; that job calls Spotify, not Discogs.
- The Discogs token and its 60 requests/minute limit are shared with Fatback. Before any Discogs run, check `ps aux | grep -E "python3.* -m scripts\.(gems|recs)" | grep -v grep` for any Fatback harvest/score/recs job, not only harvest.
- Checkpoints: docs/superpowers/plans/2026-10-12-smack-cats-gems-checkpoints.md (cross-cutting contracts there).

Before starting:
1. Read CLAUDE.md, the checkpoints file's Cross-cutting contracts, the spec docs/superpowers/specs/2026-10-12-hidden-gems-design.md, plan docs/superpowers/plans/2026-10-12-smack-cats-gems.md (Global Constraints, Review Focus, Part B), and the SDD ledger .superpowers/sdd/2026-10-12-smack-cats-gems/progress.md (rulings and deferred minors so far).
2. Gate check: `git -C /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends log --oneline main feat/fatback-gems -- scripts/gems/score.py`. If it shows no Fatback commit, stop and tell Joseph Part B is still blocked; do nothing else.
3. Invoke superpowers:subagent-driven-development and resume at Task B1 (ledger lines say which tasks are complete).

Goal:
- Task B1: rebase feat/jazz-gems onto the branch that holds the Fatback score.py commit (`git rebase feat/fatback-gems`, or `git rebase main` if Fatback has merged by then). Record the base commit hash and a ledger ruling for the base choice. Compare harvest.py/score.py hashes against the plan-time hashes in the ledger; adapt to the committed names if they changed and record each adaptation. Check what 45b1c99 changed in scripts/recs/common.py (429 handling) and say whether the sideman 429 issue is resolved. Add scripts/gems/sites.py and the --site parameter so funk output and commands are unchanged (funk cache-only regression run, api_calls 0).
- Task B2: `python3 -m scripts.gems.harvest --site jazz` in the background, only when no Fatback Discogs job is running. Log per-style counts (a style with 0 results is a wrong Discogs name: remove it and note it), label matches, lead resolution counts, total candidates, and the HTTP 429 count.
- Task B3: `python3 -m scripts.gems.score --site jazz` in the background. Log canon resolved count, owner distribution, fixed cutoff, share of canon under it (must be <= 10%), band size, passing-rating count. If fewer than 300 pass the rating gate, stop and report the numbers to Joseph; do not relax the gem definition.

Conventions: the plan's Global Constraints bind every task. Sonnet implementers and reviewers; record every ruling in the SDD ledger as "Ruling: what — why — cost if wrong".

Output: scripts/gems/sites.py and parameterized harvest.py/score.py committed on feat/jazz-gems; scripts/gems/cache/jazz/candidates.json, anchors.json, scored.json; numbers in the project log.

When done: checkpoint (ledger + project log What/Why/Next, update Status in the checkpoints file). Then write the Part C resume prompt (Part C gate: Fatback stages 3-5 committed), pbcopy it silently, append it to the checkpoints file under "## Part C Resume Prompt" with a timestamp, and recommend /clear only if the window is worth shedding.
```

## Part C Resume Prompt

(2026-10-14 17:08)

```
Continue Part C of Smack Cats Hidden Gems: Spotify TW check, jazz shortlist, per-album verification, writing picks into the jazz pack, covers, hand spot-check.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems (git worktree, branch feat/jazz-gems). Main checkout: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (branch feat/fatback-gems). The shell resets cwd to the main checkout after every command; cd into the worktree or use absolute paths every time.

Status:
- Parts A and B done. Part B commits on feat/jazz-gems: 6b4e5eb (sites.py, --site for harvest/score), bb6ff63 (jazz label fix), 5cc8fe1 (spec: jazz cutoff fixed), 35c2857 (Site.fixed_cutoff). 404 tests pass.
- Decision (Joseph, 2026-10-14): the jazz owner cutoff is a fixed 1,000, band [500, 1000). The <=10%-of-canon rule is dropped for jazz; funk keeps calibration. Do not reopen it.
- Part B outputs in scripts/gems/cache/jazz/: candidates.json (10,928), anchors.json (canon resolved 796/1000), scored.json ({cutoff, band_size, candidates}: 2,208 rated, 1,352 with passes_rating true, 102 of them lead-sourced). Candidate fields: master_id, artist, title, year, country, genres, styles, formats, labels, have, want, sources, main_release, rating, votes, release_country, credits, passes_rating, plus evidence on lead-sourced ones. Two passing masters have year None (Sun Ra "Horizon" 338647, Julius Hemphill "Raw Materials And Residuals" 337295): take the year from the main release or drop them before assign_era.
- Part C gate is met: Fatback committed stages 3-5 and Phase 6 on feat/fatback-gems (tip c2575ec, deployed, not merged to main), and c2575ec is already the base of feat/jazz-gems. If feat/fatback-gems has moved past c2575ec or merged to main, rebase onto it first and log the ruling; otherwise no rebase.
- scripts/gems/cache in this worktree is a symlink to the main checkout's cache. Jazz output goes only under cache/jazz/ and scripts/gems/out/jazz/; never write Fatback's top-level cache or out files.
- Funk albums.json now holds 330 albums (200 canon with tier "anchor", 130 picks with tier "pick"). Anything that treats the catalog as canon (a funk re-score, a jazz re-score after C4 writes picks) must filter by tier.
- Discogs token (60 requests/minute) is shared with the Fatback session. Before any Discogs or Spotify run, check `ps aux | grep -E "python3.* -m scripts\.(gems|recs)" | grep -v grep` and wait if a Fatback job shows. Spotify: account-wide 12-24 h bans happened at 0.15-0.5 s pacing; keep 2 s pacing and use the stage's --list mode (see memory spotify-rate-limit-ban). Fatback ended up settling some Spotify matches from web search (59c7598); read how before running.

Before starting:
1. Read CLAUDE.md, the checkpoints file docs/superpowers/plans/2026-10-12-smack-cats-gems-checkpoints.md (Cross-cutting contracts), the spec docs/superpowers/specs/2026-10-12-hidden-gems-design.md, plan docs/superpowers/plans/2026-10-12-smack-cats-gems.md (Global Constraints, Review Focus, Part C from line ~1131), the SDD ledger .superpowers/sdd/2026-10-12-smack-cats-gems/progress.md (rulings, deferred minors, Part B numbers), and the project log docs/superpowers/specs/2026-10-12-hidden-gems-progress.md.
2. Gate task (plan's Part C gate): read Fatback's committed stage code in full: scripts/gems/spotify.py, spotify_merge.py, shortlist.py, batches.py, quotes.py, usable.py, topup.py, pick.py, integrate.py, anchor_notes.py, discogs_covers.py, discogs_tracks.py, report.py, shelves.py, plus scripts/gems/prompts/ and commits eac2e1c..c2575ec. The plan was written before these existed and names fewer stages. Record in the ledger each stage's entry point, inputs, output schema, the Spotify direct-album URL field name, the verification batch size and facts-file schema, and the tier/anchors data contract. Where the committed pipeline differs from the plan's C1-C6, adapt to the committed code and log each adaptation as a ruling.
3. Invoke superpowers:subagent-driven-development and resume at the first Part C task without a "complete" ledger line.

Goal (plan Tasks C1-C6, adapted at the gate):
- C1: --site for the Spotify stage with a funk cache-only regression (api_calls 0, byte-equal output), then the jazz run on the 1,352 passing candidates. Log matched / rejected counts and reasons.
- C2: scripts/gems/jazz/shortlist.py with the ownership filter and taste order (order_picks from Part A). Criteria 1 (>= 200 albums from >= 80 artists, <= 3 per artist) and 3 (zero non-album or non-jazz) read off the printed checks; if criterion 1 fails, stop and report to Joseph.
- C3: per-album verification with Fatback's batch size on Sonnet workers told to WRITE files, not plan; file-check every facts file (Discogs release URL plus >= 1 written source URL); run the second independent pass; drop and log failures.
- C4: albumDNA and anchors drafted in the main loop from facts files only; write_pack.py merges into src/sites/jazz/data/albums.json and albumsDetail.json (canon gets tier "anchor", picks tier "pick"); node scripts/validate_site_pack.mjs jazz exits 0.
- C5: covers for every pick (zero missing).
- C6: 30-pick hand spot-check with random.Random(1972).sample against Discogs pages; table in the project log.

Conventions: the plan's Global Constraints bind every task. Sonnet implementers and reviewers; final whole-branch review on Opus. Every ruling goes in the SDD ledger as "Ruling: what — why — cost if wrong". The skill's task-brief script only matches numeric headings; extract lettered tasks with awk and append the plan's Global Constraints section. Zero tolerance for invented facts in albumDNA or anchors.

Output: committed jazz Spotify parameterization, scripts/gems/jazz/shortlist.py, write_pack.py, verified picks with covers in the jazz pack; numbers in the project log.

When done: checkpoint (ledger + project log What/Why/Next, update Status in the checkpoints file). Then write the Part D resume prompt (Part D gate: Fatback Phase 6, already met), pbcopy it silently, append it to the checkpoints file under "## Part D Resume Prompt" with a timestamp, and recommend /clear only if the window is worth shedding.
```

## Part D Resume Prompt

(2026-10-15 18:20)

```
Continue Part D of Smack Cats Hidden Gems: site changes (flags, Albums Picks/All toggle, jazz copy and sitemap, shelves from picks, validator), verification, then deploy only after Joseph confirms.

Working directory: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems (git worktree, branch feat/jazz-gems). Main checkout: /Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends (branch feat/fatback-gems). The shell resets cwd to the main checkout after every command; cd into the worktree or use absolute paths every time.

Status:
- Parts A-C done. Part C (2026-10-15) commits 52b1be5..ff6ba3b; numbers and the 40-pick spot-check table are in docs/superpowers/specs/2026-10-12-hidden-gems-progress.md ("Part C log").
- Jazz pack now: src/sites/jazz/data/albums.json holds 1,255 albums: the 1,000 canon albums with tier "anchor" (no other change), and 255 picks with tier "pick", spotifyUrl (direct TW album link), country, region, era, discogsMasterId, albumDNA, self-hosted coverUrl (coverManifest.json), anchors on 209 picks (407 notes); albumsDetail.json has keyTracks for all 255 picks. 206 pick artists, at most 3 each.
- The jazz validator (node scripts/validate_site_pack.mjs jazz) fails ONLY on paths.json (6 canon paths) and recommendations.json (9 canon shelves, 108 "not a pick"), so npm run build:jazz fails until Part D replaces them. Start with D1 (paths flag off for jazz, validator skipping paths when the flag is off) and D4 (shelves rebuilt from picks). Funk validator exits 0.
- Review Focus 1 is live: 178 of 255 picks have an artistId with no artists.json entry (funk has the same pattern: 126 of 130). Album page, cards, hero, search and random picker must render for them (D6 step 3).
- Era residual: 20 picks sit in free-jazz or fusion without a matching style (eras.json ranges; e.g. Sonny Clark "Blues In The Night" by its 1979 issue year). Check how the Albums era filter shows them; do not change era data without a ruling.
- Data note: the jazz anchor "together" was cleared by hand in scripts/gems/cache/jazz/anchors.json (master_id null; it matched a 1976 Oregon / Elvin Jones record). The cache is not in git; any jazz re-score must re-apply it. Any re-score must also filter the catalog by tier (picks are now in albums.json).
- Open for Joseph (not blockers): (1) the shared rating gate is measured on the main release; 3 of 40 sampled picks are under 4.2 on the Discogs master average (Kessel "Bossa Nova", Hiromi "Another Mind", Jimmy Smith "Plays Pretty Just For You"); (2) Fatback's committed funk anchor_notes.json is stale against the fixed shared template (5 notes would change on a Fatback rerun).
- Gate for Part D is met: Fatback Phase 6 (c2575ec) is the base of feat/jazz-gems. If feat/fatback-gems has moved past c2575ec or merged to main, rebase onto it first and log the ruling; otherwise no rebase.
- Fatback session may be active in the main checkout; never write its files. Shared site files (src/types, App.tsx, Header, Albums/Album/Home pages, validate_site_pack.mjs) are edited only in this part, after confirming no Fatback phase is mid-flight (check git log of feat/fatback-gems and the Fatback checkpoints file docs/superpowers/plans/2026-10-12-fatback-gems-checkpoints.md).

Before starting:
1. Read CLAUDE.md, the checkpoints file docs/superpowers/plans/2026-10-12-smack-cats-gems-checkpoints.md (Cross-cutting contracts), the spec docs/superpowers/specs/2026-10-12-hidden-gems-design.md (Site settings, Success criteria 4, 6, 7), plan docs/superpowers/plans/2026-10-12-smack-cats-gems.md (Global Constraints, Review Focus, Part D from line ~1271), the SDD ledger .superpowers/sdd/2026-10-12-smack-cats-gems/progress.md (Part C rulings and deferred minors), and the project log.
2. Gate task (plan's Part D gate): read src/App.tsx, src/types/site.ts, src/types/index.ts, src/components/layout/Header.tsx, src/pages/Albums.tsx, src/pages/Album.tsx, src/pages/Home.tsx and scripts/validate_site_pack.mjs in full; the plan's code targets plan-time shapes. Record in the ledger where the committed code differs and log each adaptation as a ruling. Keep Fatback's names.
3. Invoke superpowers:subagent-driven-development and resume at the first Part D task without a "complete" ledger line.

Goal (plan Tasks D1-D6, adapted at the gate):
- D1: paths and anchorsBrowsable flags (funk paths true / anchorsBrowsable false; jazz referencePages false, connections false, historicalEvents false, paths false, anchorsBrowsable true); routes, nav and Home sections gated; funk unchanged.
- D2: Picks / All toggle on the Albums page (default Picks, ?show=all survives reload and shared links, existing ?era/&q filters apply inside the pool; loading, error, empty, success states).
- D3: jazz copy in src/sites/jazz/config.ts reframed for recommendations (written in the main loop); sitemap lists only live routes.
- D4: jazz shelves rebuilt from picks (by label or scene, sideman trails, digger reissues, recent Bandcamp Daily); shelves under 5 albums not rendered; shelf titles and blurbs written in the main loop from verified facts; reuse scripts/gems/shelves.py with a site parameter rather than forking.
- D5: validator checks for jazz picks (criterion 4: direct Spotify TW link, Discogs master, written source, cover entry) and paths skipped when the flag is off; jazz validator exits 0.
- D6: npm run build:jazz, build:funk, typecheck, lint pass; browser check in a fresh context (Home picks only, Albums toggle, a pick page and a canon page render, removed routes show 404 with working nav, nav shows Home and Albums; Fatback pages unchanged); final whole-branch review on Opus. Deploy (npm run deploy:jazz) is outward-facing: ask Joseph before running it.

Conventions: the plan's Global Constraints bind every task. Sonnet implementers and reviewers; final whole-branch review on Opus. Every ruling goes in the SDD ledger as "Ruling: what — why — cost if wrong". The skill's task-brief script only matches numeric headings; extract lettered tasks with awk and append the plan's Global Constraints section. TypeScript strict, no any, interface over type, early returns, every changed UI surface handles loading/error/empty/success. Published prose (copy, shelf blurbs) is written in the main loop from verified facts. Zero tolerance for invented facts.

Output: committed Part D changes on feat/jazz-gems, green builds and validator for both sites, browser-check notes and numbers in the project log; merge or PR left to Joseph via superpowers:finishing-a-development-branch.

When done: checkpoint (ledger + project log What/Why/Next, update Status in the checkpoints file). Present the merge/PR options to Joseph; do not merge or push without his decision.
```
