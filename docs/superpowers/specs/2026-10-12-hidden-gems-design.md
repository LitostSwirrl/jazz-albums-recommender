# Hidden Gems — Design Spec

Date: 2026-10-12
Status: approved in brainstorm 2026-10-12; awaiting written-spec review

## Goal

Smack Cats becomes an album recommendation site built around hidden gems: albums with strong
quality evidence and low general popularity, ranked by closeness to Joseph's Spotify taste.
Everything that is not album recommendation is switched off for Smack Cats. Fatback is
unaffected.

## Decisions (locked in brainstorm)

- **Gem definition — layered.** A quality floor plus low general popularity decides what counts
  as a gem. Taste affinity then orders the gems. Owned albums are excluded.
- **Canon catalog — keep, stop featuring.** The existing 1000 albums stay in the data, keep
  their album pages, and stay searchable. No Home surface draws from them.
- **Features removed from Smack Cats:** Eras + Era pages, Timeline, Parallel Timeline
  (Jazz & Society), Connection Finder (influence graph), Artists + Artist pages, Paths + Path
  pages.
- **Remaining Smack Cats pages:** Home, Albums, Album, NotFound.
- **Approach:** extend the existing `scripts/recs/` pipeline (approach A). No parallel pipeline.
- **Fatback:** routes, nav, data, and visuals unchanged.

## Diagnosis this design answers

1. Home's hero, Today's Pick, and random picker draw from the canon catalog, whose most
   represented artists are Ellington (16), Coltrane (14), Monk (13), Mingus (12), Miles (12).
2. The July scoring (`build_recommendations.py`) rewards consensus: reddit mention counts,
   RYM chart rank, Pitchfork presence, and affinity to already-loved artists. Novelty is 15% of
   the score and the canon penalty starts only at Discogs haves > 25k.
3. A probe on the cached Discogs data (1,381 releases; rating ≥ 4.2, rating_count ≥ 15,
   haves < 2,000) yielded 356 releases from 202 artists, including Clifford Jordan *Glass Bead
   Games*, Stanley Cowell *Musa*, Pharoah Sanders *Pharoah*, Mal Waldron *The Call*. It also let
   through 7" singles, non-jazz records from the label crawl, and duplicate pressings of the
   same album. Haves/wants in the cache come from the master's main release only, so they
   undercount album-level popularity.

## Part 1 — Candidate sources

All new fetchers follow the existing pattern: HTTP cached under `scripts/recs/cache/`
(gitignored), polite rate limits, independently re-runnable, unmatched/rejected items reported,
never silently dropped.

### 1a. Discogs crawl, corrected (`fetch_discogs.py`)

- **Album-level stats.** Popularity = sum of `in_collection` / `in_wantlist` across all versions
  of the master (`/masters/{id}/versions`). First plan step verifies that this endpoint returns
  per-version community stats; if it does not, fall back to main-release stats and record that
  in progress.md (the popularity thresholds below then get re-tuned against that scale).
- **Rating** stays the main release's community rating and count (masters carry no rating).
- **Format filter.** Keep only full-length albums: format includes `LP` or `Album` (or `CD` with
  `Album`); reject `Single`, `EP`, `7"`, `Promo`-only, and `Compilation`. Live albums pass
  (they carry `Album`).
- **Genre filter.** Discogs `genres` must include `Jazz`.
- **Dedup** at master level; one record per master.

### 1b. Sideman trails (new stage in `fetch_discogs.py`)

For each owned album (matched to Discogs), read personnel credits; for each credited player
(instrument roles, not engineering/design/writing roles), fetch their leader releases and add
them as candidates with reason `sideman` pointing to the owned album.

### 1c. Collector labels (`fetch_discogs.py` label list)

Add: Strata-East, Black Jazz, Tribe, India Navigation, Three Blind Mice, MPS, Muse, Enja,
BYG Actuel, SteepleChase. Existing labels stay.

### 1d. Crate-digger reissues (new `fetch_reissues.py`)

Crawl Discogs label catalogs for: BBE (J Jazz series), Mr Bongo, Wewantsounds, Blue Note
Tone Poet series, Jazz Is Dead, Strut. Map each reissue to its original master and add the
original as a candidate with reason `reissue` (label, series, reissue year). The original
master's stats are used for scoring, not the reissue's.

### 1e. Bandcamp Daily jazz column (new `fetch_bandcamp_daily.py`)

Scrape the monthly "Best Jazz" column archive. Extraction of artist/album/date from article
HTML is deterministic (page structure), not LLM. Each entry links to its column URL as the
source. Matched to Discogs masters for quality/popularity stats; entries with no Discogs match
are kept only if they have ≥ 1 other quality signal.

### 1f. Reddit, re-scoped (`fetch_reddit.py`)

Use only cached threads whose title matches underrated / hidden gem / obscure / overlooked /
deep cut patterns. Existing LLM extraction step (model extracts album mentions only; counting
and aggregation in code). Worker model floor is Sonnet, so the extraction model changes from
haiku-tier to Sonnet. Output reason `reddit_gem` with thread URLs.

## Part 2 — Scoring (`build_recommendations.py`)

Deterministic, interpretable, no LLM.

- **Quality** = Bayesian-adjusted Discogs rating:
  `(n * r + m * C) / (n + m)`, `n` = rating count, `r` = rating, `C` = mean rating across all
  candidates, `m` = 20. RYM average and Pitchfork score, where present, are added as
  normalized secondary quality evidence.
- **Popularity** = `log10(master haves + 1)` combined with `log10(Last.fm album listeners + 1)`
  (`album.getInfo`), each normalized across candidates.
- **Hard filters** (all must pass): rating count ≥ 15; adjusted rating ≥ 4.0; not owned
  (existing ownership set); Discogs genre Jazz; full-length album.
- **Gem score** = normalized quality minus normalized popularity, starting at equal weights
  (1.0 / 1.0); retuned only if success criteria 1 or 4 fail, with the change logged in
  progress.md. Final order = gem score bucketed into 0.1-wide bands, sorted by taste affinity
  within each band.
- **Removed positive signals:** reddit mention counts, RYM chart rank. Both measure consensus.
  Pitchfork stays only as quality evidence.
- **Diversity cap:** at most 3 gems per leader artist.
- **Reasons** shown per gem, each with a source URL: Discogs master page (always present),
  sideman link, reissue label/series, Bandcamp Daily column, reddit thread.

## Part 3 — Data shape

- Gems join `src/sites/jazz/data/albums.json` with `"gem": true` and a slim `gemStats` object
  (adjusted rating, rating count, master haves, wants, Last.fm listeners). Canon albums get no
  new field; absence of `gem` means canon. Heavy fields (reasons, descriptions, tracks) go to
  `albumsDetail.json` per the existing split.
- Gems that already exist in the canon catalog are flagged `gem: true` in place, not duplicated.
- Each gem needs: cover (existing cover pipeline → `/covers/*.webp` via `coverManifest.json`),
  Spotify or Apple Music link (existing link scripts; Spotify search URL as last fallback), a
  short `albumDNA` description written from cited facts only (label, year, personnel, source
  reasons).
- `recommendations.json` is replaced by gem shelves built from the gem set; its "Tonight" picks
  become gem picks.
- `validate_site_pack.mjs` gains checks: every `gem: true` album has `gemStats`, a Discogs
  master URL, a cover entry, and at least one streaming URL.

## Part 4 — Site changes

- **Feature flags.** Add `eras`, `timeline`, `artists`, `paths` to `siteConfig.features`.
  Jazz: all four off, plus existing `connections` and `historicalEvents` off. Funk: values that
  reproduce its current behaviour. Routes, nav items, and page sections read the flags; no
  component names a site.
- **Redirects.** For disabled features, their routes (`/eras`, `/era/:id`, `/timeline`,
  `/artists`, `/artist/:id`, `/paths`, `/path/:id`, `/influence`, `/context`) redirect to `/`.
- **Nav (jazz):** Home, Albums. The Explore dropdown already disappears when empty.
- **Home (jazz):** hero, Today's Pick, random picker, and shelves draw only from `gem: true`
  albums. Shelves: by label or scene, sideman trails, digger reissues, recent (Bandcamp Daily).
  Shelves under 5 albums are not rendered.
- **Albums page:** Gems / Canon / All filter, default Gems; supports an `artist` query filter.
- **Album page:** artist name links to `/albums?artist=<id>` when `artists` is off; era shown
  as plain text when `eras` is off; gem albums show their reasons with source links. Related
  albums prefer gems.
- **`sitemap.xml`** (jazz) lists only live routes.
- **UI states:** every changed surface handles loading, error, empty, success (existing lazy
  chunk patterns).

## Success criteria

1. ≥ 200 gems, from ≥ 80 distinct leader artists, no artist above 3.
2. Zero singles/EPs/non-jazz in the gem set (automated check on format/genre fields).
3. Hand spot-check of 30 random gems against their Discogs master pages: title, artist, year,
   label, rating, haves match. Results logged in progress.md.
4. < 10% of gems overlap the canon catalog; none of the 50 most-owned canon albums is a gem.
5. Every gem has a cover, a Discogs master URL, and a streaming link.
6. `npm run build:jazz`, `npm run build:funk`, `npm run typecheck`, `npm run lint` pass.
7. Live checks after deploy: Fatback's routes and nav unchanged; Smack Cats' removed routes
   redirect to `/`; Home shows only gems.

## Out of scope

- Deleting code for removed features (it stays, flag-gated, since Fatback uses it).
- Changes to Fatback data or features.
- In-browser personalization or any backend.
- Scheduled pipeline reruns; reruns stay manual.

## Known costs

- 200+ new albums need covers, streaming links, and descriptions.
- Discogs is rate-limited to 60 requests/minute; full crawl (versions + sideman + labels +
  reissues) runs for hours. All responses are cached, so reruns are cheap.
- Canon albums keep era/artist data that no Smack Cats surface displays.
