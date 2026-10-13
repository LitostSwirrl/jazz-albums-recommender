# Smack Cats Hidden Gems -- Cross-Session Checkpoints

> For multi-session work. After each part, the agent writes the next resume prompt, copies it silently with pbcopy, and appends it here. After /clear, paste the clipboard into a new session to continue.
>
> Rules: append only, never edit past prompts. Every prompt is self-contained (a new session sees only CLAUDE.md plus the pasted prompt).

## Status

- **Part 0 -- Worktree setup**: done (2026-10-12)
- **Part A -- Jazz-only modules**: done (2026-10-13), commits 9d09a31..804539c; sideman live run pending
- **Part B -- Shared harvest and scoring with a site parameter**: B1-B2 done (2026-10-13, 8e3f19f, 12f37d5); B3 stopped at the yield check (cutoff 122 < 500 floor, 0 passing), waiting on Joseph's cutoff decision
- **Part C -- Spotify, shortlist, verification, writing**: waiting on Fatback stages 3-5
- **Part D -- Site changes and deploy**: waiting on Fatback Phase 6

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
