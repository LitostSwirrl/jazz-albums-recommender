# Fatback Hidden Gems — Design and Plan

Date: 2026-10-12
Status: draft, awaiting Joseph's review

## Goal

Fatback becomes an album recommendation site. The recommended albums are about 150 hidden gems. The current 200 canonical albums stay in the data as anchors: they are named on gem pages ("if you know X, try this") but are never pushed as picks.

## Rulings (2026-10-12)

- Pages: Home, Albums, Album, Paths. Eras, Timeline and Artist pages are dropped from Fatback only; jazz is untouched.
- Canon: anchors only.
- Streaming: a direct Spotify album link is mandatory for every gem.
- Geography: global funk (Afro, Brazilian, Anatolian, Japanese, Thai, Caribbean, plus US regional and library music).
- Instrumental lean stays (not re-asked; current catalog is ~64% instrumental or instrumental-led, gems should be at least that).

## Calibration probe (done 2026-10-12)

Nine records, Discogs numbers summed across every pressing of the album, plus a Spotify search in the Taiwan market:

| Album | Owners on Discogs | Want/own | Rating (votes) | Spotify TW |
|---|---|---|---|---|
| The Meters — Look-Ka Py Py | 9,502 | 1.21 | 4.68 (185) | yes |
| Parliament — Mothership Connection | 33,951 | 1.74 | 4.53 (656) | yes |
| Cymande — Cymande | 23,003 | 2.24 | 4.63 (452) | yes |
| Witch — Lazy Bones!! | 3,949 | 1.42 | 4.43 (56) | yes |
| Ebo Taylor — Love and Death | 1,779 | 1.26 | 4.55 (20) | not found |
| Erkin Koray — Elektronik Türküler | 2,862 | 1.78 | 4.68 (47) | yes |
| Lafayette Afro Rock Band — Malik | 5,607 | 3.46 | 4.66 (101) | yes |
| Black Merda — Black Merda | 2,863 | 3.05 | 4.40 (99) | not found |
| Ofege — Try and Love | 2,830 | 2.58 | 4.66 (89) | yes |

What this settles:
- Owner count separates canon (9.5k–34k) from gems (1.8k–5.6k). It is the main obscurity signal.
- The want/own ratio does not separate them (canon 1.2–2.2, gems 1.3–3.5). Dropped from the definition.
- Rating is a quality floor only; everything here scores 4.4–4.7. Gems have few votes (20–101), so the vote minimum must be low.
- 2 of 6 gems returned nothing on Spotify. Some of that may be search misses rather than true absence; the real run retries looser queries before rejecting. Expect Spotify to remove roughly a quarter to a third of candidates.

## Gem definition (checkable)

A candidate qualifies when all hold:
1. Discogs owners summed across all pressings below a cutoff, starting at 6,000. Final cutoff set in Phase 1 by running the 200 anchors through the same scorer: at most 10% of anchors may fall under it.
2. Rating at least 4.2 on the main release, from at least 15 votes.
3. Direct Spotify album link that resolves in the Taiwan market, passing the same match audit the current catalog used (title tokens, no live/remix/deluxe mismatch, year sanity).
4. A single-artist album: no various-artists compilations, no best-of sets. Reissue labels mostly reissue original albums, but they also put out many compilations; those are excluded.
5. Not already in the catalog.

## Candidate sources

1. **Reissue label catalogs on Discogs.** Each reissue is traced back to its original album. Starting list: Numero Group, Now-Again, Analog Africa, Soundway, Strut, Jazzman, Tramp Records, Mr Bongo, BBE, Be With, Luv N' Haight, Soul Jazz Records, Far Out, Light in the Attic, Habibi Funk, Vampisoul. The final list is printed with each label's matched Discogs entity before the sweep.
2. **Session players on the anchors.** Discogs personnel credits on the 200 anchors give players who also led or played on obscure records. These candidates come with a built-in, sourced connection to an anchor.
3. **Discogs style search** (Funk, Afrobeat, Soul-Jazz, Jazz-Funk and others) to catch records no reissue label touched. Whether Discogs search can sort or filter usefully here gets checked in Phase 1; if not, this source is dropped and the drop is noted.

Reddit discussion mining (the jazz pipeline's Reddit stage) is held back for v1. It adds an AI extraction step and its value over the sources above is unproven.

## Pipeline

New directory `scripts/gems/`, reusing the disk-cached, rate-limited HTTP helper in `scripts/recs/common.py` so reruns cost no API calls.

| Stage | Output | Check |
|---|---|---|
| 1. Harvest candidates from the three sources | `cache/candidates.json` | Per-source counts printed; label matches printed for eyeballing |
| 2. Trace each to its original album and score it | `cache/scored.json` | Anchor calibration report; cutoff fixed at ≤10% anchors passing |
| 3. Spotify check, Taiwan market | `cache/spotify.json` | Match audit; every rejection listed with its reason |
| 4. Shortlist | `out/shortlist.json`, ~250 | Spread report: region, decade, instrumental share |
| 5. Per-album verification | `out/facts/*.json` | Each gem: Discogs release URL plus at least one written source (label page, Bandcamp liner notes, Dusty Groove, AllMusic); a second independent pass re-checks every entry |
| 6. Final pick of ~150, anchor links, writing | albums.json, albumsDetail.json | Every anchor id exists; every claim in a note traces to the facts file |
| 7. Covers and tracklists | coverManifest, albumsDetail | Reuse `resolve_cover_urls.py`, `fetch_covers.py --site funk`, `fetch_funk_tracklists.py`; counts reported, gaps named |

Discogs runs about 3 calls per candidate at 1.1 s spacing; 1,500 candidates is roughly 80 minutes cold, near zero when cached.

Who does what: stages 1–4 and 7 are scripts. Stage 5 fans out to Sonnet workers in batches of about 25, returning structured facts with source URLs. The recommendation text and anchor notes in stage 6 are written in the main loop from those facts, since it is published prose.

## Data model

- `albums.json`: new `tier: "pick" | "anchor"` (all 200 current albums become `anchor`); new `country` on every album; gems carry `anchors: [{ id, note }]`, 1–2 per gem, where `note` is one sourced sentence on the connection (shared players, same producer, same scene, documented influence).
- Era stays: it drives filter chips and colors even with the Eras pages gone. Gems are placed by year using the ratified ranges.
- Validator (`scripts/validate_site_pack.mjs`) checks `tier`, that every anchor id exists and is an anchor, and that every pick has a Spotify URL.

## Site changes (Fatback only)

- New feature flag `referencePages` (jazz true, funk false) gating the Eras, Era, Timeline, Artists and Artist routes, their nav links, and artist links inside album pages and cards (the artist name becomes plain text).
- Picks only on Home (hero, Today's Pick, random picker, shelves) and the Albums grid. Anchor album pages stay reachable through gem pages, so anchor links never break.
- Album page for a gem: the recommendation text, then an "If you know" block showing the anchor covers with their notes.
- Albums page: add a region filter next to the era chips. With a global catalog, region is the natural way to browse. This is a new feature; cut it if not wanted.
- Shelves (`recommendations.json`) rebuilt around gems. The current six are built on canon.
- Paths: the four current paths are canon routes. Rewritten as 4–6 gem routes, each starting from an anchor.
- Copy in `src/sites/funk/config.ts` reframed for recommendations; sitemap regenerated.

## Verification gate before deploy

Validators, typecheck, lint, both builds green. Browser click-through of Fatback in a fresh context (home, albums with filters, a gem page, an anchor page reached from a gem, a path, the 404 for a dropped route) and a jazz regression check (home, albums, artist, eras, timeline unchanged). Then `npm run deploy:funk` and a check of the live site. Approving this plan approves that deploy.

## Effects worth knowing

- The artist photo work from phase 5b (94/110) goes unused on Fatback once Artist pages are gone. The data stays in place.
- Gems with a few dozen Discogs votes are less certain picks than canon with hundreds. The rating floor guards against bad records, not against taste mismatch.
