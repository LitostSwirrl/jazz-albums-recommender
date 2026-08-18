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
- [x] Phase 3: content production — DONE (2026-08-18, commits ba8bb3e, 8fe095b, 89f6693). Gate: validator exit 0, typecheck + build:funk green, two-pass entity verification clean, covers 198/200, deployed + live-verified (200 albumDNA entries and webp covers confirmed in the served bundle).
- [x] Phase 4: paths + launch polish — DONE + both sites deployed and live-verified (2026-08-18). Pilot complete.
- [x] Phase 5 (post-pilot, user-scoped): home shelves, nav restructure, tracklists + streaming links — DONE + both sites deployed and live-verified (2026-08-18).

## Open blockers

None. Open items tracked in spec §Open items (Umami id, typography pass, slug availability).

## Phase 5b execution log (2026-08-18, artist photos)

**What.** User asked for maximum artist-photo coverage. New `scripts/fetch_funk_artist_images.py`: MusicBrainz artist match (normalized-name + alias equality, score floor) → Wikidata via MB url-rels → P18 Commons image at 800px, falling back to the Wikipedia page image. Result 94/110 covered: 78 fresh resolutions, 12 reused from the jazz pack (overlapping artists — Herbie Hancock, Miles Davis, Roy Ayers etc.), plus hand-mapped Wikipedia pages for Roger Troutman (MB matched Roger Whittaker — caught in audit), Charles Wright, Tower of Power (MB matched the Horn Section entity), and a Commons file for The Blackbyrds (1974). Every URL range-request verified; three jazz-reused URLs turned out to be dead (Jimmy Smith, Lonnie Liston Smith, Lou Donaldson 404) — re-resolved for funk AND fixed in the jazz pack, which had been serving broken images for those three. ArtistPhoto gained the same proxy→direct retry ladder AlbumCover has (it previously gave up after one wsrv failure — the cover-poisoning bug shape). 16 artists remain photo-less after Commons search and Wikipedia page-image sweeps found nothing usable (their articles genuinely carry no image; Yussef Kamaal's page only offers the Black Focus album cover, rejected as not-a-photo): butcher-brown, dumpstaphunk, el-michels-affair, fatback, funk-inc, galactic, ghost-note, ronnie-laws, sault, slave, sugarman-3, surprise-chef, the-poets-of-rhythm, trouble-funk, tuxedo, yussef-kamaal — they render the initials avatar. Audit table with each match's MB entity + disambiguation in `scripts/out/fatback/artist_images.json`. Both sites deployed + live-verified.

## Phase 5 execution log (2026-08-18, post-pilot user request)

**What.** User asked for: home collection carousels after "Discover Something New", Artists/Albums moved next to Home in the nav, Timeline out of the Explore dropdown, and every album carrying a track listing plus a mandatory Spotify link (YouTube nice-to-have). Up-front rulings: nav changes apply to both sites with Timeline top-level everywhere; full tracklists (not curated key tracks); YouTube as deterministic search links; shelves only (no "Tonight" grid). Delivered: (1) Nav — order Home/Artists/Albums/Paths/Eras/Timeline, Explore holds only flag-gated items and disappears when none are enabled (so Fatback has no dropdown). (2) Fatback home shelves — `discover` flag on with a shelves-only recommendations.json: six collections (Slow Burn, Caught Live, The Brooklyn Tape Machines, Machine Funk, Brass First, New Pocket Openers), 61 unique albums; live membership DNA-verified, label membership checked against the label field. (3) Tracklists — `scripts/fetch_funk_tracklists.py` pulls each album's MusicBrainz release-group (from the coverUrl mapping) and takes the tracklist of the release nearest the original year; all 200 albums now have keyTracks in albumsDetail.json; the Album page heading is site copy (`keyTracksHeading`: funk "Tracks", jazz "Key Tracks"). (4) Spotify — `scripts/fetch_funk_spotify.py` resolved links with a match audit (roman-numeral/number token equality, remix/live/deluxe suffix checks, year sanity): 197/200 direct album links, 3 as Spotify search links because the albums are genuinely absent from Spotify US (Brother Jack McDuff Live!, Funkadelic's One Nation Under a Groove, Soulive's Turn It Out). All 200 got youtubeUrl search links. (5) Cover fixes found by the rg-title audit: live-at-the-apollo (was Volume II art), the-in-crowd (was a greatest-hits comp), sign-o-the-times (was the Live! album), superfly (was a 1999 "and more" reissue rg) — all four re-pointed to canonical release-groups with refetched art; funk-overload turned out to HAVE Cover Art Archive art under its correct rg (Phase 3 had missed it), so covers are now 199/200 (dance-lesson-2 remains the only gap).

**Why (notable calls).**
- Tracklist source of truth is the MusicBrainz release nearest the album's original year; where a release-group only carries late-reissue data the canonical rg was re-located via artist browse (green-onions, funkadelic, kool-and-the-gang, the-meters, sex-machine, dirty-mind). Clearly marked "(Bonus …)" tracks and [silence] filler were stripped; enter-the-37th-chamber trimmed to its fifteen-track standard edition to match its own verified DNA.
- Spotify links that resolve to same-album reissues (Rudy Van Gelder / Deluxe / Expanded editions) were accepted; wrong-album traps (Gap Band VI for IV, live versions of studio albums) were caught by the audit and hand-fixed from printed candidates.
- recCoverManifest/rec albums reference the CAA URLs (not local paths) because AlbumCover only accepts http URLs and maps to self-hosted copies via coverManifest.
- timelineNavSubtitle copy field removed (nav restructure made it unused).

**Next.** Nothing scheduled. If analytics is ever wanted for Fatback, the Umami id in spec §Open items is the remaining setup.

## Phase 4 execution log (2026-08-18)

**What.** User rulings up front: keep 110 artists, accept the ~58%/64% instrumental mix, give Fatback its own typography. Wrote 4 paths in `src/sites/funk/data/paths.json` (james-brown-tree 13, organ-grease 13, sampled-shelf 10, party-starter 12; all 48 ids verified against the catalog; every factual claim in path copy checked against the already-verified albumDNA before writing — sampling claims in sampled-shelf only where the DNA states them). Empty-state fixes in shared code: Artist page hides the Biography section when bio is empty, hides the Influenced by/Influenced lists behind the connections flag (both no-ops for jazz), Paths page gets an empty-grid message. Era filter chips no longer truncate to the first word: new optional `Era.shortName` + `eraShortName()` helper in utils/strings, used at all 7 chip sites; funk eras got shortName values (jazz has none, so its rendering is bit-identical). Design pass per frontend-design: per-site `theme.css` loaded via `@site` alias in main.tsx overrides the `:root` tokens in index.css (jazz theme.css is an empty ruleset); Fatback palette #1c1410 bg / #f2e7d5 text / #d98136 + #d9a04a accents; fonts Bricolage Grotesque (display/heading) + Hanken Grotesk (body) + IBM Plex Mono; funk era colors brightened to #8a5a2e→#d9a04a (old darkest #5c3a21 was illegible as text on the dark bg); manifest colors aligned. index.html theme-color, loading colors, and fonts href are now `%SITE_*%` tokens fed from three new SiteConfig fields. Per-site outDir: builds write `dist/<site>/`, firebase targets point at their own directory — bare `firebase deploy` can no longer ship one site's bundle to both. Funk sitemap regenerated with all 326 real routes. Gate: validators, typecheck, lint, both builds green; click-through of both sites in fresh browser contexts (funk: home/paths/path/albums/album incl. no-cover dance-lesson-2/artist/eras/timeline/influence-404/discover-redirect; jazz regression: home/albums/artist/paths unchanged); both deployed and live-verified.

**Why (notable calls).**
- sw.js VERSION not bumped: navigations are network-first, hashed assets change name, and the new Google Fonts href is a different URL (cache miss) — no stale-theme path exists.
- Loading-screen font stack changed from `'Inter', system-ui` to `system-ui` for both sites (Inter is not loaded on funk; during the pre-JS flash neither site has webfonts yet, so this is visually inert on jazz).
- eraShortName helper also applied to the graph ArtistNode (jazz-only component) for consistency; output unchanged for jazz.
- Spotted during click-through, left alone (jazz frozen, pre-existing): one jazz Today's Pick shows "Coleman Hawkins · null" year.

**Next.** Nothing scheduled — the pilot's four phases are complete. Open items live in spec §Open items (Umami id for Fatback if analytics wanted; template-quality debt: EraId union jazz-typed, ERA_DISPLAY_NAMES/genre-era heuristic inert on funk).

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
