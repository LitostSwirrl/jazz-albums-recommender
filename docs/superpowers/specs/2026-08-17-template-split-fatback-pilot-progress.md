# Template Split + Fatback Pilot — Progress

Spec: 2026-08-17-template-split-fatback-pilot-design.md

## End goal

One codebase serving per-site packs; Fatback (instrumental-leaning funk/soul, ~200 albums) live as a sibling site; jazz site unchanged.

## Decisions

- One repo with `src/sites/<name>/` packs, `@site` Vite alias, `VITE_SITE` build switch. Rejected: separate template repo (three repos to maintain).
- Pilot features: Paths + Eras/timeline only. Connections graph, historical events, Discover flagged off (content cost, not code cost).
- Curation: instrumental-led 70/30 — strict-instrumental rejected because the history reads wrong without James Brown/Sly.
- Name: Fatback. Hosting: second site in the smack-cats-jazz Firebase project via targets.
- sw.js stays shared: SW caches are per-origin, no cross-site collision.
- index.html per-site values via Vite HTML env replacement (title, meta, Umami id, loading text).

## Status

- [x] Brainstorm + scope decisions (2026-08-17)
- [x] Spec written
- [ ] User reviews spec
- [ ] Implementation plan (writing-plans)
- [x] Phase 1: template extraction — DONE + deployed live (2026-08-17, commits 7770dff..5e2d25f on feat/template-split-fatback). Firebase note: ck991004@gmail.com added as project Owner (was GCAA-account only); org-parent check pending (user follow-up).
- [x] Phase 2: Fatback scaffold — DONE + live at https://fatback-funk.web.app (2026-08-17; slug `fatback` was reserved, fallback per spec). 10 verified placeholder albums, 6 eras, PWA assets, flags off, no analytics. Awaiting final whole-branch review + merge.
- [x] Phase 3: content production — DONE except final deploy (2026-08-18, commits ba8bb3e, 8fe095b, 89f6693). Gate: validator exit 0, typecheck + build:funk green, two-pass entity verification clean, covers 198/200. Deploy blocked on expired Firebase credentials (needs `firebase login --reauth`).
- [ ] Phase 4: paths + launch polish

## Open blockers

- `npm run deploy:funk` fails on expired Firebase credentials — user must run `firebase login --reauth`, then deploy + live-verify (last Phase 3 step).
- Other open items tracked in spec §Open items (Umami id, typography pass, slug availability).

## Phase 3 execution log (2026-08-18)

**What.** Fixed `fetch_covers.py` (required `--site` argument, per-site paths, missing-coverUrl guard; `--limit` runs truncate the manifest — restore from git after smoke tests). Catalog drafted in the main loop (200 albums across the 6 ratified eras, year always inside the era's range), then 19 parallel Opus workers verified every album against Wikipedia/Discogs/AllMusic and wrote albumDNA; 8 more workers verified all 110 artists (lifespans, formation years, canonical names). After merge, a second, independent 10-worker adversarial pass re-checked every entry: 5 errors and ~20 unsupported claims found, all fixed in albums.json (per-album source URLs kept in `scripts/out/fatback/merge_report.json`). Covers: new `scripts/resolve_cover_urls.py` maps artist+title to a MusicBrainz release-group (`primarytype:album` — a type audit caught 19 single-sleeve matches, all re-resolved) and stores the Cover Art Archive front-500 URL; `fetch_covers.py --site funk` self-hosted 198/200 as WebP. `dance-lesson-2` and `funk-overload` have no cover art anywhere in CAA and ship without one. Era keyArtists rebuilt; new-pocket description rewritten to scope claims to named bands (Vulfpeck self-release + 2019 MSG, Khruangbin/BBNG/Colemine/Big Crown on independents).

**Why (deviations and rulings).**
- Artist count is 110, above the spec's 60-80 estimate. A 200-album catalog with era coverage lands there naturally; trimming to 80 would cut the boogie/disco wing (Chic, Michael Jackson, Zapp, Gap Band) or force repetitive multi-album depth. Flag for user review; trimming is a delete-only operation if wanted.
- Instrumental mix (worker-verified tags): 85 instrumental + 25 instrumental-led + 80 vocal among the 190 new albums, i.e. ~58% strict-instrumental, ~64% counting instrumental-led. Below the 70/30 stance; P-Funk/boogie and the vocal canon pull it down. Reported as-is rather than distorting the canon.
- Band years encoding ruled: birthYear = formation; deathYear only when a group definitively ended with no revival (so Parliament, Funkadelic, Ohio Players, Slave render as active — the verify pass flagged these against Wikipedia infobox spans; kept by policy). Persons = lifespan. Scaffold's Parliament 1968-2018 corrected to 1968-.
- Mercy, Mercy, Mercy! corrected to 1967 by the workers → moved to classic-funk to respect the ratified era ranges (soul-jazz-roots caps at 1966).
- `sex-machine` (Phase 2 scaffold DNA) conflated the 1970 studio J.B.'s with the 1969 Augusta live horns — rewritten.
- Albums keep no `spotifyUrl` (jazz-only field); artistsDetail/albumsDetail stay empty (bios are not in Phase 3 scope).

**Next (Phase 4).** Deploy + live-verify first (blocked on reauth). Then: 3-4 paths, real funk sitemap routes, empty-state fixes in shared code (/paths empty grid, empty Biography heading), design pass (theme-color + loading colors still jazz's #1a1917/#9a9590, typography), per-site outDir consideration, final click-through of both sites. Template-quality debt unchanged (EraId union jazz-typed; validator is the funk gate).

## Phase 3 preconditions and carry-notes (from execution ledger, 2026-08-17)

- Step 0 of Phase 3: fix the data-pipeline scripts. `scripts/fetch_covers.py` is internally inconsistent (COVERS_DIR updated, ALBUMS_PATH/MANIFEST_PATH still point at deleted src/data/ — crashes on launch); ~15 other scripts still hard-code src/data/. Add a site argument rather than re-hardcoding.
- Funk era year ranges (classic-funk 1965-1974, rare-groove 1985-2009, new-pocket 2010-) deliberately deviate from spec §4 and are RATIFIED — do not re-derive from the spec; album placements depend on them.
- Funk artist birth/death years use band formation/disband semantics and were not entity-verified (albums were) — verify in the artist pass. Parliament 1968-2018 will render oddly as a lifespan.
- Funk Home stays visually bare until covers land: HeroFeature/getDailyPicks/picker all gate on coverUrl.
- Copy contract: `albumsDescriptionSuffix`/`artistsDescriptionSuffix` follow an interpolated "{count} " prefix; eraTransitions renders a 4-column grid — keep exactly 4 entries.
- new-pocket era description over-generalizes from Vulfpeck's story — tighten when real catalog lands.
- Phase 4 owns: empty-state fixes in shared code (/paths empty grid, empty Biography heading), real funk sitemap routes, per-site outDir consideration (bare `firebase deploy` would ship one dist to both targets), Fatback design pass (theme-color, loading colors #1a1917/#9a9590 still jazz's, typography).
- Template-quality debt (non-blocking): EraId union is jazz-typed (funk data never typechecked — validator is the funk gate); ERA_DISPLAY_NAMES + genre-era heuristic provably inert on funk data.

## Notes

- 19 src files import from `src/data/` — the alias migration surface.
- Umami id currently hard-coded in index.html (public, fine per reference_umami_credentials memory).
- Jazz covers: 807 files in public/covers must not ship in Fatback deploy — the reason for per-site public dirs.
