# Hidden Gems — Progress

## End goal
Smack Cats recommends hidden gems only (quality floor + low popularity, ranked by taste).
Non-album features off for Smack Cats; Fatback unchanged. Spec:
`2026-10-12-hidden-gems-design.md`.

## Decisions
- Gem = layered (quality + low popularity decide; taste orders). Chosen 2026-10-12.
- Canon 1000 kept, not featured.
- Cut from Smack Cats: Eras, Timeline, Jazz & Society, Connection Finder, Artists, Paths.
- Extend `scripts/recs/` rather than build a parallel pipeline (reuses 401 MB cache + tests).
- Features switched off by per-site flags, code kept, because Fatback shares it.

## Findings so far
- Discogs cache probe: 356 releases / 202 artists pass rating ≥ 4.2, count ≥ 15, haves < 2,000.
  Noise: 7" singles, non-jazz from label crawl (999 of 1,381 releases came via label), duplicate
  pressings.
- Fetcher reads the master's main release only, so haves/wants undercount.
- Uncommitted sister-site Header/config changes in the working tree predate this task; not touched.

## Spec revision 2 (2026-10-12)
The Fatback session's plan was approved and its Phase 1 had started in `scripts/gems/` when
this spec was approved. Per the approved recommendation (build shared parts once; first
session defines them), shared parts were realigned to its contracts:
- Pipeline moves from `scripts/recs/build_recommendations.py` to the shared `scripts/gems/`.
- Gem score formula (adjusted rating minus normalized popularity, Last.fm listeners, RYM and
  Pitchfork as quality evidence) dropped in favour of the shared checkable definition above.
  The Fatback calibration probe showed owner count summed across pressings separates canon
  from gems; one definition for both sites avoids two scorers.
- `gem: true` + `gemStats` replaced by the shared `tier` field.
- Separate `eras` / `timeline` / `artists` flags replaced by the shared `referencePages` flag.
- Artist names on album pages become plain text (shared behaviour), not a link to an Albums
  filter.
- Removed routes fall through to the existing 404 page (shared behaviour), not a redirect.
- Spotify search URL fallback removed; direct TW-market link required.
- "Gems in canon flagged in place" removed; canon albums are excluded from picks by definition.

## Steps
- [x] Brainstorm, design approved
- [x] Spec written
- [x] Spec reviewed by Joseph (v1)
- [x] Spec revision 2: aligned with Fatback contracts
- [x] Implementation plan: `docs/superpowers/plans/2026-10-12-smack-cats-gems.md`
- [x] Revision 2 + plan reviewed by Joseph (2026-10-12, subagent-driven execution)
- [x] Part A (jazz-only lead sources, taste ordering, era assignment): commits 9d09a31..804539c on feat/jazz-gems, each task reviewed
- [x] Part B1-B2: site parameter (8e3f19f), jazz harvest (label fix 12f37d5)
- [x] Part B3: jazz owner cutoff fixed at 1,000 (Joseph, 2026-10-14; 35c2857); 1,352 pass the rating gate
- [x] Part C: Spotify TW links, shortlist, verification, 255 picks with texts, covers and tracklists in the jazz pack; 40-pick spot-check (2026-10-15)

## Part A log (2026-10-13)
- What: lead format + merge; Bandcamp Daily column scraper; reddit gem-thread filter; sideman trails; affinity math extracted from build_recommendations into affinity_parts and reused by order_picks; era assignment.
- Live results: Bandcamp Daily 80 articles, 1047 album leads, 0 skipped (2017-2026; 2018 and 2019 thin, 10 and 11 leads, likely older slugs outside the matcher; not widened without a verified slug). Reddit: 1 gem thread, 118 album leads. Sideman: owned albums by top-100 artists = 420; valid numbers in run 3 below.
- Why: review fixes beyond the plan text: Bandcamp pagination ends on HTTP 404 (live at page 5) and malformed or None player entries skip only the bad player; sideman appearances dedupe on Discogs release id (7 edition pairs such as Kind Of Blue + Legacy Edition would otherwise fake the two-owned-albums threshold); empty normalized titles (CJK) are unresolved rather than matched to the first search hit.
- Why: sideman live run deferred until the Fatback harvest exits; both share one Discogs token and 60 requests/minute.
- Next: Part B (site parameter for harvest/score, jazz harvest, jazz calibration), after the Fatback session commits its Phase 2.

## Sideman run 1 (2026-10-13, invalid)
- What: started 00:46 after Fatback harvest pid 14804 exited; a second Fatback harvest (pid 39157) started 00:48 on the same Discogs token. 406 of 429 API calls returned HTTP 429. Owned 420, unresolved 414, players 3, leads 0, failed paging 3. leads.json rewritten with 1163 merged leads (bandcamp 1047, reddit 118, sideman 0).
- Why invalid: the shared request helper retries a 429 once; a failed album lookup counts as unresolved, the same as a genuine miss. Failed responses are not cached, so a rerun refetches only the failures.
- Next: rerun sideman + leads after pid 39157 exits (queued in background); log run 2 counts here and treat them as the sideman numbers.

## Sideman run 2 (2026-10-13, invalid)
- What: started 01:04:29; Fatback `scripts.gems.score` (same Discogs token) started the same minute. 395 of 423 API calls returned HTTP 429. Owned 420, unresolved 404, players 7, leads 8, failed paging 6. leads.json now 1169 merged (bandcamp 1047, reddit 118, sideman 8; evidence sideman 7).
- Why invalid: the wait condition checked only for the Fatback harvest, not score.
- Next: run 3 waits until no `scripts.gems.*` / `scripts.recs.*` job is running for two consecutive checks.

## Sideman run 3 (2026-10-13, valid)
- What: queued run 3 died in a power outage before starting; rerun at 10:57 with Discogs quota at 60/60 and no Fatback Discogs job running (only `scripts.gems.spotify`, which calls Spotify). 0 HTTP 429. 1238 API calls, 191 cache hits.
- Counts: owned 420, unresolved 160, players on >= 2 owned albums 150, sideman leads 2112, failed paging 0.
- Merged: leads.json 3108 (bandcamp 1047, reddit 118, sideman 2112 before cross-source dedupe); evidence by source bandcamp_daily 1046, sideman 1960, reddit_gem 118.
- Next: Part B, gated on the Fatback `scripts/gems/score.py` commit on main.

## Part B log (2026-10-13)
- What (B1): rebased feat/jazz-gems onto feat/fatback-gems (Fatback has not merged to main); scripts/gems/sites.py and --site for harvest and score (8e3f19f). Funk regression on a scratch cache: 0 API calls, all four outputs byte-equal to Fatback's. Fatback's files had changed since the plan (hashes 2866ac8, 2aa47b9): its exact label names kept ("Habibi Funk", "Vampi Soul"); its funk-family style set became a per-site field; score also rates every candidate carrying lead evidence; harvest counts every HTTP 429.
- Why: the 45b1c99 change to the shared request helper only stops on Retry-After over 300 s (Spotify's multi-hour bans). A Discogs 429 is still retried once, so the sideman 429 problem is not fixed in code; avoiding concurrent Discogs jobs is what prevents it.
- What (B2): jazz harvest run 1 11:40-17:10, run 2 after the label fix until 18:01. All 13 styles returned results (Hard Bop 1212, Post Bop 1289, Modal 591, Free Jazz 1019, Avant-garde Jazz 464, Soul-Jazz 1920, Cool Jazz 724, Bop 3043, Fusion 1984, Contemporary Jazz 1906, Latin Jazz 842, Free Improvisation 412, Big Band 972). Labels: "Enja" matched a 102-release side entity and "Riverside" matched "Riverside (2)" (8 titles); corrected to "Enja Records" (#32614) and "Riverside Records" (#34094) in 12f37d5. "Tribe" matched "Tribe (3)" (#100848), the Detroit label (Ranelin, Harrison, Belgrave). Result: 10,928 candidates; by source style 16,074, label 3,097, lead 737; 0 HTTP 429.
- Leads (3,108): already in the pool 629, newly resolved 108, under 500 owners 703, not genre Jazz 11, unresolved 1,657. Unresolved, from cached searches: Bandcamp releases with no Discogs master 662; sideman singles and compilations 580 (correctly excluded); masters without an Album/LP format tag (CD-only, DVD) 172; leader-name mismatch 161 (e.g. "Art Blakey" vs "Art Blakey & The Jazz Messengers"); other no results 80. The shared exact-name match is unchanged because loosening it would change funk output.
- What (B3): calibration run 1 hit a DNS outage (77 failed searches) and was rerun. Clean run: canon resolved 796/1000; owners min 3, p5 66, p10 122, p20 259, p25 368, median 1,376, max 308,420. Cutoff fixed at 122, 79 canon albums under it (9.9%). Owner band [500, 122) is empty: 0 rated, 0 passing.
- Why stopped: 30.5% of the resolved canon has fewer than 500 owners (16.1% of pre-1990 canon), so the 10%-of-canon rule and the 500-owner floor cannot both hold for jazz. 54 of the 79 albums under the cutoff are from 1990 or later; others are CD-era compilation titles in albums.json (Art Tatum "Swings" 2002, Benny Goodman "The King Swings" 1993). Fatback for comparison: cutoff 2,020, band 5,152, 2,051 rated, 1,513 passing.

| Cutoff | Canon under it | Band (500 to cutoff) |
|---|---|---|
| 122 | 9.9% | 0 |
| 1,000 | 44.2% | 4,605 |
| 1,500 | 51.9% | 6,509 |
| 2,000 | 55.9% | 7,548 |
| 3,000 | 61.3% | 8,649 |

- Next: Joseph decides the jazz cutoff rule; then rerun score (the rating calls are new: about 2 per rated candidate).
- Decision (Joseph, 2026-10-14): the jazz cutoff is fixed at 1,000 owners, band [500, 1000). The 10%-of-canon rule is dropped for jazz; funk keeps calibration. Spec success criterion 2 amended (5cc8fe1); `Site.fixed_cutoff` added (35c2857).
- What (B3 run 3, 2026-10-14 15:36-17:07): canon resolved 796/1000, median 1,369.5 owners; 352 canon albums (44.2%) under 1,000. Band 4,605; rated 2,208 (1,028 from 1995 on, plus every lead-sourced candidate), 0 errors; 1,352 pass the rating gate, 102 of them lead-sourced. Passing median: 706 owners, rating 4.52. 3,620 API calls, 0 HTTP 429.
- Passing by decade: 1950s 34, 1960s 164, 1970s 470, 1980s 124, 1990s 88, 2000s 132, 2010s 166, 2020s 172, no year 2 (Sun Ra "Horizon", Julius Hemphill "Raw Materials And Residuals"). By search country: US 601, Germany 174, UK 108, France 78, Japan 77, Europe 69, Italy 33, Worldwide 32, Poland 22, Brazil 20, Norway 16, Denmark 13, Finland 10, Netherlands 10.
- Why: 1,352 is well over the 300 floor, so Part C has room for the Spotify, ownership and per-artist filters. The two masters with no year need the year from their main release in Part C, or they are dropped.
- Next: Part C (Spotify TW check, shortlist, verification, writing). Gate met: feat/fatback-gems c2575ec (Phase 6) is already the base of feat/jazz-gems.

## Part C log (2026-10-14)
- What (gate): Fatback's committed pipeline runs shortlist, then verification, then the Spotify check on the verified pool only (73b1bae), because Spotify bans the whole developer account for 12-24 hours after a few hundred fast searches. The plan had Spotify first. The account is banned until about 01:32 CST 2026-10-15, so jazz follows the committed order.
- What (C1): `--site` on every shared stage jazz runs (Spotify, batches, quote check, usable facts, anchor links, anchor notes, Discogs covers and tracklists), outputs under `scripts/gems/out/jazz/` (2bb00ab). Funk regression with the network blocked: every output byte-equal to Fatback's files, 0 API calls.
- What (C2): `scripts/gems/jazz/shortlist.py` (acffcd2): 1,352 eligible, 400 shortlisted in taste order from 301 artists, at most 3 each, 0 singles, EPs, compilations or non-Jazz masters. The ownership filter drops nothing: the 68 owned albums in the candidate pool all have more than 1,000 owners (Kind Of Blue 308,420), so the owner band already excludes them.
- What (C3): 16 batches of 25, one Sonnet worker each, rules in `scripts/gems/prompts/verify_jazz.md`. First pass: ok 374, unsourced 15, reject 11. The 15 unsourced were cases where the shared web-search allowance ran out mid-run; a retry once search returned made all 15 ok. Rejects: compilations or later assemblies (Coltrane "Living Space", Mingus "Shadows", Dolphy "Vintage Dolphy", Barney Kessel "Blue Soul", a two-session Sonny Clark LP) and records outside jazz (Latin Playboys, Shining, Ryusenkei, Haruko, Junko Ohashi, Stelvio Cipriani's "Tentacles" score).
- Quote check against the raw page text: 1,909 facts, 1,725 verbatim, 9 near, 165 Discogs credit lines, 10 on unreachable pages, 0 missing. Second pass over all 389 ok albums: pass 348, fix 40, fail 1 (Esther Marrow, source page unreachable). Most fixes are a release year that the cited page gives differently (often the recording year was used) or a claim that says more than its quote.
- Fit and thin screen (Fatback's rule): 45 excluded, 43 because no fact that passed both checks describes the music (only dates, labels and personnel), 2 because the facts place them outside jazz (Quincy Jones "In Cold Blood", Nancy Wilson "Life, Love And Harmony").
- Anchor links: 347 of 400 shortlisted albums share a credited player with at least one of 726 canon albums (Discogs credits, 0 HTTP 429).
- Pool for Spotify: 340 albums meet every pick condition except the Spotify link (1950s 19, 1960s 47, 1970s 85, 1980s 27, 1990s 31, 2000s 37, 2010s 40, 2020s 54).
- Why: verification and the screens cost no Spotify searches, so they ran during the ban; the Spotify check then covers only the 340.
- Spotify (Joseph, 2026-10-14 evening: use web search as Fatback did, instead of waiting for the API ban): `scripts/gems/spotify_web.py` drives a logged-out browser over open.spotify.com search (Taiwan connection) and records the result cards in Fatback's file format; `spotify_merge.py --site jazz` runs them through the shared matcher and checks. 340 of 340 searches returned cards. The matcher accepted 248 (16 from cached API answers, 232 from web cards); a reworded second search added none. Of the 92 it rejected, 16 are the same record under a variant title (a subtitle after a colon, a Japanese title, a recording-year date) and were added by hand, each with its basis.
- Every match was then checked by comparing the Spotify album page's tracklist with the Discogs main release. 8 automatic matches were wrong (Kenny G "Innocence" matched a lullaby album; Bobby Timmons "The Soul Man" a different record of the same name; Air Raid a different band; Bill Evans "The Solo Sessions Vol. 1" matched Vol. 2, corrected by hand). Result: 264 matched, 76 not on Spotify TW, 7 excluded as wrong matches.
- Pick (`scripts/gems/jazz/pick.py`): 255 picks from 206 artists, at most 3 each, 0 singles, EPs, compilations or non-Jazz masters (criteria 1 and 3). Dropped from the 400: 11 rejected in verification, 76 without a Spotify TW link, 54 excluded (45 thin or outside jazz, 7 wrong Spotify matches, 2 whose review facts came from a third-party mirror site), 2 bootleg or DVD formats, 1 with too few usable facts, 1 failing the second pass. Owned: 0.
- Contradicted fields: a Wikipedia infobox release date overrides the Discogs master year in 3 picks (Eddie Harris "The In Sound" 1966, Curtis Fuller "Bone & Bari" 1958, Gábor Szabó "Belsta River" 1978); labels keep the Discogs main-release label (Fourplay "Journey" Bluebird, Bobby Matos Philips). Each with its basis in `out/jazz/field_resolutions.json`.
- Album texts: 255, written from facts that passed both checks, each listing the fact indices it rests on (`out/jazz/dna.json`). A mechanical check removed 6 details the facts do not carry (cities, a year read from a title, first names absent from the facts and the Discogs credits). A second reader compared every sentence with its facts and flagged 43 phrases; 42 were fixed (missing attributions, dropped qualifiers, words stronger than the source, three claims that conflict with Discogs credits, one song attached to the wrong record).
- Anchor notes: 407 notes on 209 picks, from players credited both on the pick and on a canon album. The final review found four false notes caused by canon albums matched to the wrong Discogs record (Mingus "Pithecanthropus Erectus" to a 1988 compilation, "Together!" to a 1976 Oregon / Elvin Jones album, ECM's "Azimuth" to the Brazilian band Azymuth). For jazz, an anchor is now used only when its Discogs master's title and artist agree with the canon album (59 of 796 dropped), and "Together!" was cleared by hand. Template fixes: a shared lead credit no longer reads "leads X by Y"; A&R, cover-art, reissue-producer and similar credits no longer make links; a leader's own group ("McCoy Tyner Trio") reads as the leader's record. Fatback's committed notes were not regenerated; a rerun would change 5 of its 65 notes (Fred Wesley, Sugarman 3, "Black Talk!.", "Purdie Good!." twice).
- Pack (`scripts/gems/jazz/write_pack.py`): albums.json holds 1,255 albums, the 1,000 canon albums as tier "anchor" with no other change, and 255 picks with Spotify link, country, region, era and Discogs master id. Eras (after the final review moved 36 picks that had fallen into free jazz or fusion with no matching style): contemporary 147, hard bop 48, fusion 43, free jazz 12, bebop 5. Validator: every album, tier, pick and anchor check passes; it still fails on paths.json (6 paths) and recommendations.json (9 shelves of canon albums), which Part D replaces.
- Covers: 255 of 255 self-hosted (Cover Art Archive 195, Discogs master image 60). Tracklists: 255 of 255 from the Discogs main release.
- Spot-check (criterion 5): Discogs blocks headless browsers, so the master and main-release pages were read in a visible Chrome window. `random.Random(1972).sample` drew 30 picks; title, artist, label, rating and owners match on all 30; year matches on 29, the exception being the deliberate "Bone & Bari" resolution (Discogs gives the 1957 recording year). Ten more from the same generator match on every field.

| # | Pick (Discogs master) | Title | Artist | Year | Label | Rating (main release) | Owners |
|---|---|---|---|---|---|---|---|
| 1 | Christian Schwindt Quintet – For Friends And Relatives ([646468](https://www.discogs.com/master/646468)) | match | match | match | match | match | match |
| 2 | Dianne Reeves – Good Night, And Good Luck. (Music From And Inspired By The Motion Picture) ([888858](https://www.discogs.com/master/888858)) | match | match | match | match | match | match |
| 3 | Barney Kessel – Bossa Nova ([381469](https://www.discogs.com/master/381469)) | match | match | match | match | match | match |
| 4 | Cecil Taylor – Live At The Cafe Montmartre ([199841](https://www.discogs.com/master/199841)) | match | match | match | match | match | match |
| 5 | Charlie Hunter Quartet – Natty Dread ([193925](https://www.discogs.com/master/193925)) | match | match | match | match | match | match |
| 6 | Albert Mangelsdorff Quintet – Tension ([206762](https://www.discogs.com/master/206762)) | match | match | match | match | match | match |
| 7 | Jackie McLean – Jackie McLean & Co. ([392609](https://www.discogs.com/master/392609)) | match | match | match | match | match | match |
| 8 | 'Big' John Patton – 'The Way I Feel' ([407689](https://www.discogs.com/master/407689)) | match | match | match | match | match | match |
| 9 | Nicola Conte – Rituals ([109233](https://www.discogs.com/master/109233)) | match | match | match | match | match | match |
| 10 | Jack Wilson – Something Personal ([357721](https://www.discogs.com/master/357721)) | match | match | match | match | match | match |
| 11 | Christian McBride – Conversations With Christian ([2605625](https://www.discogs.com/master/2605625)) | match | match | match | match | match | match |
| 12 | Dezron Douglas – Atalaya ([2871880](https://www.discogs.com/master/2871880)) | match | match | match | match | match | match |
| 13 | Alice Coltrane – Translinear Light ([210306](https://www.discogs.com/master/210306)) | match | match | match | match | match | match |
| 14 | Arve Henriksen – Cartography ([345381](https://www.discogs.com/master/345381)) | match | match | match | match | match | match |
| 15 | Kenny Dorham – Blue Bossa In The Bronx (Live From The Blue Morocco) ([3832527](https://www.discogs.com/master/3832527)) | match | match | match | match | match | match |
| 16 | Hiromi – Another Mind ([458034](https://www.discogs.com/master/458034)) | match | match | match | match | match | match |
| 17 | Thad Jones – The Magnificent Thad Jones Volume 3 ([404036](https://www.discogs.com/master/404036)) | match | match | match | match | match | match |
| 18 | Joe Henderson – Consonance: Live At The Jazz Showcase ([4211466](https://www.discogs.com/master/4211466)) | match | match | match | match | match | match |
| 19 | Oliver Nelson – Black, Brown And Beautiful ([304230](https://www.discogs.com/master/304230)) | match | match | match | match | match | match |
| 20 | Sonny Clark – Blues In The Night ([579314](https://www.discogs.com/master/579314)) | match | match | match | match | match | match |
| 21 | Horace Silver – Silver In Seattle: Live At The Penthouse ([4016206](https://www.discogs.com/master/4016206)) | match | match | match | match | match | match |
| 22 | Sun Ra – Inside The Light World (Sun Ra Meets The OVC) ([3508818](https://www.discogs.com/master/3508818)) | match | match | match | match | match | match |
| 23 | Benny Golson – Gettin' With It ([810209](https://www.discogs.com/master/810209)) | match | match | match | match | match | match |
| 24 | Cortex – Pourquoi ([169933](https://www.discogs.com/master/169933)) | match | match | match | match | match | match |
| 25 | Stan Getz Quartet – Getz At The Gate (Live At The Village Gate, Nov. 26, 1961) ([1566075](https://www.discogs.com/master/1566075)) | match | match | match | match | match | match |
| 26 | Bobby Hutcherson – Live At Montreux ([141279](https://www.discogs.com/master/141279)) | match | match | match | match | match | match |
| 27 | Chris Botti – A Thousand Kisses Deep ([670429](https://www.discogs.com/master/670429)) | match | match | match | match | match | match |
| 28 | Curtis Fuller – Bone & Bari ([522009](https://www.discogs.com/master/522009)) | match | match | 1958 vs 1957 (resolution) | match | match | match |
| 29 | Anouar Brahem, Anja Lechner, Django Bates, Dave Holland – After The Last Sky ([3797139](https://www.discogs.com/master/3797139)) | match | match | match | match | match | match |
| 30 | Kenny Wheeler – Music For Large & Small Ensembles ([395635](https://www.discogs.com/master/395635)) | match | match | match | match | match | match |
| 31 | Eero Koivistoinen Music Society – Wahoo! ([55046](https://www.discogs.com/master/55046)) | match | match | match | match | match | match |
| 32 | Jimmy Smith – Plays Pretty Just For You ([347564](https://www.discogs.com/master/347564)) | match | match | match | match | match | match |
| 33 | George Braith – Two Souls In One ([344214](https://www.discogs.com/master/344214)) | match | match | match | match | match | match |
| 34 | Dollar Brand / Don Cherry / Carlos Ward – The Third World-Underground ([530324](https://www.discogs.com/master/530324)) | match | match | match | match | match | match |
| 35 | Kenny Barron – Peruvian Blue ([546898](https://www.discogs.com/master/546898)) | match | match | match | match | match | match |
| 36 | Terumasa Hino Quintet – Into The Heaven ([953893](https://www.discogs.com/master/953893)) | match | match | match | match | match | match |
| 37 | Bill Frisell – Unspeakable ([1316067](https://www.discogs.com/master/1316067)) | match | match | match | match | match | match |
| 38 | George Duke – Illusions ([207265](https://www.discogs.com/master/207265)) | match | match | match | match | match | match |
| 39 | Chet Baker – At Onkel Pö's Carnegie Hall Hamburg 1979 ([1163992](https://www.discogs.com/master/1163992)) | match | match | match | match | match | match |
| 40 | Brandee Younger – Brand New Life ([3052751](https://www.discogs.com/master/3052751)) | match | match | match | match | match | match |

- Finding: the shared rating gate (4.2 from at least 15 votes) is measured on the main release. On the Discogs master-page average, 3 of the 40 sampled picks fall under 4.2: Barney Kessel "Bossa Nova" 4.10 (51 ratings), Hiromi "Another Mind" 4.08 (72), Jimmy Smith "Plays Pretty Just For You" 4.19.
- Why: verification and the screens ran while the Spotify API was banned; tracklist comparison was added because the title matcher alone was wrong 8 times in 248.
- Next: Part D (site changes). It must start with the Paths flag and the shelves rebuilt from picks, since the jazz validator fails until both land.

## Part D log (2026-10-16)

- What: the jazz site switches to recommendations. Flags: jazz `referencePages`, `connections`, `historicalEvents` and the new `paths` are off, the new `anchorsBrowsable` is on; funk has `paths` on and `anchorsBrowsable` off. Routes, nav, the 404 page's second button and the album page's historical-context block follow the flags. Nav shows Home and Albums.
- Albums page: Picks / All toggle (default Picks, `?show=all` in the URL), chip lists from the active set, era chips only for eras with albums in the set. Header search covers all 1,255 albums. Canon album pages link into the All set.
- Copy: tagline "Jazz Albums Worth Finding", home title "Jazz Worth Finding", description from the data (255 picks, 21 countries). Sitemap: 307 URLs (home, albums, 255 pick pages, 50 canon pages); no era, artist, timeline, influence, context or path URLs.
- Shelves (scripts/gems/out/jazz/shelves.json, built by `python3 -m scripts.gems.shelves --site jazz`; shelves under 5 albums are dropped): Sideman Trails 23, From Bandcamp Daily's Jazz Column 8, Japanese Releases 1970-1984 9, Brazil and Argentina 1964-2025 8, Through the Reissue Labels 6, Blue Note 38, ECM 29, Impulse! 9, Prestige 9, Nonesuch 9; 137 albums on shelves, 118 picks on none. The collector labels in the spec (Strata-East, Black Jazz, Tribe, India Navigation, Three Blind Mice, Muse) have 0-1 picks each, so no shelf.
- Validator: paths.json skipped when `paths` is off; every pick needs a direct Spotify album URL, a cover manifest entry, a Discogs master id and an ok verification facts file with a non-Discogs source. Jazz and funk exit 0.
- Checks: typecheck, lint, build:jazz, build:funk green; 512 Python tests pass. Browser (Playwright, fresh contexts): Home shows 140 distinct albums, all picks; a pick with no artists.json entry renders the artist as plain text; nine old routes (/artist/miles-davis, /era/bebop, /eras, /artists, /paths, /path/guitar-lineage, /influence, /timeline, /context) show the 404 page with working nav; Albums 255 Picks / 1,255 All; `?show=all&era=hard-bop&q=blue` gives 105 on load, reload and a new tab, 17 after switching to Picks; Fatback local matches production on nav, shelves, Albums chips, 404, Paths and an album page.
- Why: spec decisions (album recommendation only, canon kept but not featured).
- Live (2026-10-16, Joseph's go-ahead): `main` fast-forwarded to d21271e (includes Fatback phases 1-6) and pushed; `npm run deploy:jazz` released to https://smack-cats-jazz.web.app. Production check in a fresh browser context: title "Jazz Worth Finding | Smack Cats", nav Home | Albums, 140 distinct Home albums all picks, 10 shelves, 307-URL sitemap, /artist/miles-davis, /era/bebop, /paths, /influence, /timeline show the 404 page with nav, Albums 255 by default and 105 for `?show=all&era=hard-bop&q=blue`, a pick page and Kind of Blue render, no console errors.
- Fatback was not redeployed; its live build is c2575ec. The shared code on `main` was checked against it locally (identical pages), so the next `deploy:funk` changes nothing visible.

## Open
- Reddit gem threads: only 1 of 383 cached threads matches; spec keeps reddit cache-only.
- The validator enforces the Discogs master id; the Discogs release URL is in the verification records (238 of 255 facts files list it), not checked at build time.
- Rating gate measured on the main release; 3 of 40 sampled picks are under 4.2 on the master average (Joseph to decide whether that matters).
- Do not edit `scripts/gems/` or shared site files while the Fatback session is mid-phase.
