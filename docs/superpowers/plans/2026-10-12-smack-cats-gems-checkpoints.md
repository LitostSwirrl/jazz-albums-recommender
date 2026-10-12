# Smack Cats Hidden Gems -- Cross-Session Checkpoints

> For multi-session work. After each part, the agent writes the next resume prompt, copies it silently with pbcopy, and appends it here. After /clear, paste the clipboard into a new session to continue.
>
> Rules: append only, never edit past prompts. Every prompt is self-contained (a new session sees only CLAUDE.md plus the pasted prompt).

## Status

- **Part 0 -- Worktree setup**: done (2026-10-12)
- **Part A -- Jazz-only modules**: done (2026-10-13), commits 9d09a31..804539c; sideman live run pending
- **Part B -- Shared harvest and scoring with a site parameter**: waiting on Fatback Phase 2 commit (prompt below)
- **Part C -- Spotify, shortlist, verification, writing**: waiting on Fatback stages 3-5
- **Part D -- Site changes and deploy**: waiting on Fatback Phase 6

## Cross-cutting contracts (shared by every session)

- **Main checkout**: `/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends` (branch main; the Fatback session works here)
- **Worktree**: `/Users/jinsoon/Docs/Projects/personal/jazz_albums_recommends-jazz-gems`, branch `feat/jazz-gems`. `.env`, `scripts/recs/cache`, `scripts/gems/cache` are symlinks into the main checkout; never `git add` them (excluded in `.git/info/exclude`)
- **Read order** at session start: CLAUDE.md -> spec `docs/superpowers/specs/2026-10-12-hidden-gems-design.md` -> plan `docs/superpowers/plans/2026-10-12-smack-cats-gems.md` (the part's section) -> SDD ledger `.superpowers/sdd/2026-10-12-smack-cats-gems/progress.md` (recovery map: completed tasks are never re-dispatched) -> project log `docs/superpowers/specs/2026-10-12-hidden-gems-progress.md`
- **Execution**: superpowers:subagent-driven-development; Sonnet implementers and task reviewers, final whole-branch review on Opus. The skill's task-brief script only matches numeric headings; extract lettered tasks with the awk in the ledger's pre-flight rulings and append the plan's Global Constraints section
- **Discogs**: one token shared with the Fatback session (60 requests/minute). Never run a Discogs-bound job while `ps aux | grep -E "scripts\.(gems|recs)"` shows a Fatback job
- **Shared files**: never edit `scripts/gems/harvest.py`, `scripts/gems/score.py`, or shared site files while the Fatback session is mid-phase; only inside a gate task after rebasing onto its commit

---
