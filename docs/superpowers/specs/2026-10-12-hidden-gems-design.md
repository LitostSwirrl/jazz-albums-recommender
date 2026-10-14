# Smack Cats Hidden Gems — Design Spec

Date: 2026-10-12
Status: approved 2026-10-12, revision 2. Shared parts follow `2026-10-12-fatback-gems-design.md`

## Goal

Smack Cats becomes an album recommendation site built around hidden gems: albums with strong
quality evidence and low general popularity, ordered by closeness to Joseph's Spotify taste.
Everything that is not album recommendation is switched off for Smack Cats. Fatback's
behaviour is whatever its own spec defines; this spec changes nothing there.

## Decisions (locked in brainstorm)

- **Gem definition — layered.** A quality floor plus low general popularity decides what counts
  as a gem. Taste affinity orders the gems. Owned albums are excluded.
- **Canon catalog — keep, stop featuring.** The existing 1000 albums stay in the data, keep
  their album pages, and stay browsable on the Albums page. No Home surface draws from them.
- **Features removed from Smack Cats:** Eras + Era pages, Timeline, Parallel Timeline
  (Jazz & Society), Connection Finder (influence graph), Artists + Artist pages, Paths + Path
  pages.
- **Remaining Smack Cats pages:** Home, Albums, Album, NotFound.
- **Streaming:** a direct Spotify album link that resolves in the Taiwan market is mandatory
  for every gem (adopted from the Fatback spec).

## Shared with Fatback (owned by the Fatback spec)

One implementation for both sites. Smack Cats adds a site parameter and jazz-specific inputs;
it does not fork any of these.

| Shared part | Fatback contract | Smack Cats use |
|---|---|---|
| Pipeline | `scripts/gems/` (harvest → score → Spotify check → shortlist → verify → write → covers), HTTP through `scripts/recs/common.py` cache | Same stages, run with a site parameter; jazz label list and jazz-only sources added |
| Gem definition | Owners summed across all pressings below a cutoff calibrated on the site's canon (≤ 10% of canon under it); rating ≥ 4.2 from ≥ 15 votes; direct Spotify TW link; single-artist, no compilations/best-ofs; not in catalog | Same, except the owner cutoff is fixed at 1,000 (Joseph, 2026-10-14: calibrating on the 1000 jazz canon albums gave 122, below the 500 floor); plus Discogs genre Jazz and not owned (Spotify library) |
| Data model | `tier: "pick" \| "anchor"` on every album; picks carry optional `anchors: [{ id, note }]` | Canon = `anchor`, gems = `pick`; anchors only where a sourced connection to a canon album exists |
| Verification | Each pick: Discogs release URL + ≥ 1 written source; second independent pass re-checks | Same |
| Page flag | `referencePages` gates Eras, Era, Timeline, Artists, Artist routes, nav links, and artist links (artist name becomes plain text) | Jazz flips to `false` |
| Home | Picks only on hero, Today's Pick, random picker, shelves | Same |

## Jazz-specific parts (owned by this spec)

### Candidate sources (added to the shared harvest for `site=jazz`)

1. **Collector labels:** Strata-East, Black Jazz, Tribe, India Navigation, Three Blind Mice,
   MPS, Muse, Enja, BYG Actuel, SteepleChase, plus labels already in `scripts/recs/` for jazz.
2. **Crate-digger reissue labels:** BBE (J Jazz series), Mr Bongo, Wewantsounds, Blue Note
   Tone Poet series, Jazz Is Dead, Strut. Each reissue is traced to its original master. Final
   list printed with each label's matched Discogs entity before the sweep.
3. **Sideman trails from the Spotify library:** players credited on owned albums
   (instrument roles only), and their leader releases. Uses the cached
   `scripts/recs/cache/spotify_library.json` and `taste_profile.json`.
4. **Bandcamp Daily monthly jazz column:** deterministic scrape of the column archive (artist,
   album, column URL, date). Entries enter the same scorer; the column URL counts as the
   written source.
5. **Reddit gem threads:** from the already-extracted cache
   (`scripts/recs/cache/reddit_extracted/`), only threads whose title matches underrated /
   hidden gem / obscure / overlooked / deep cut. No new LLM extraction. Candidates enter the
   same scorer.

### Ordering

Among albums that pass the definition: sort by the existing taste-affinity score from
`taste_profile.json` (artist, label, sideman overlap), ties broken by fewer owners. Diversity
cap: at most 3 picks per leader artist.

### Site settings (jazz pack)

- `referencePages: false`.
- New flag `paths` (jazz `false`, funk `true`) gating `/paths`, `/path/:id`, the nav link and
  Home's Paths section. Needed because Fatback keeps Paths.
- Existing `connections: false`, `historicalEvents: false`.
- New setting `anchorsBrowsable` (jazz `true`, funk `false`): when true, the Albums page shows
  a Picks / All toggle, default Picks; when false, the grid shows picks only (Fatback rule).
- Nav: Home, Albums.
- Shelves (`recommendations.json`) rebuilt from picks: by label or scene, sideman trails,
  digger reissues, recent (Bandcamp Daily). Shelves under 5 albums are not rendered.
- `sitemap.xml` lists only live routes.
- Copy in `src/sites/jazz/config.ts` reframed for recommendations.

## Success criteria

1. ≥ 200 picks from ≥ 80 distinct leader artists, no artist above 3.
2. Owner cutoff fixed at 1,000 (amended 2026-10-14; the ≤ 10%-of-canon calibration gave 122,
   below the 500 floor); the canon owner distribution and the share of canon under 1,000 logged
   in progress.md.
3. Zero singles, EPs, compilations, or non-Jazz-genre masters among picks (automated check).
4. Every pick: direct Spotify album link resolving in the TW market, Discogs release URL, ≥ 1
   written source, cover entry. Validator enforces it.
5. Hand spot-check of 30 random picks against their Discogs pages (title, artist, year, label,
   rating, owners). Results logged in progress.md.
6. `npm run build:jazz`, `npm run build:funk`, `npm run typecheck`, `npm run lint` pass.
7. Browser check in a fresh context: Smack Cats Home shows picks only; Albums toggle works;
   a pick's page and a canon page render; removed routes show 404; nav shows Home and Albums.
   Fatback regression: its pages as defined by its own spec unchanged by this work.

## Sequencing

The Fatback session is active in `scripts/gems/` and will add `referencePages`, `tier`, the
anchors block, and the picks-only Home. This work does not edit those files while that session
is mid-phase.

1. Jazz-only work that touches no shared file can start immediately: jazz label list,
   Bandcamp Daily scraper, reddit gem-thread filter, sideman-trail harvest (new files).
2. Site parameter added to `scripts/gems/` after the Fatback scoring stage is committed.
3. Jazz site changes after the Fatback site changes (its Phase 6) are committed.

## Out of scope

- Deleting code for removed features (flag-gated; Fatback uses some of it).
- Any change to Fatback data, features, or its gem definition.
- In-browser personalization or any backend.
- Scheduled reruns.

## Known costs

- 200+ new albums need covers, verified facts, and descriptions; descriptions are published
  prose and are written in the main loop from the verified facts.
- Discogs is rate-limited (1.1 s spacing); a cold jazz crawl runs for hours, cached afterwards.
- Expect Spotify TW availability to remove a quarter to a third of candidates (Fatback probe:
  2 of 6 gems missing); the harvest must over-collect accordingly.
- Canon albums keep era/artist data that no Smack Cats surface displays.
