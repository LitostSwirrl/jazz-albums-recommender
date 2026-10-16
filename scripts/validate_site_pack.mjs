import { existsSync, readFileSync } from 'node:fs';

const site = process.argv[2];
if (!site) {
  console.error('usage: validate_site_pack.mjs <siteId>');
  process.exit(1);
}
const dir = `src/sites/${site}/data`;
const { siteConfig } = await import(new URL(`../src/sites/${site}/config.ts`, import.meta.url).href);
const GEMS_OUT = { funk: 'scripts/gems/out', jazz: 'scripts/gems/out/jazz' }[site];
const SPOTIFY_ALBUM = /^https:\/\/open\.spotify\.com\/album\/[A-Za-z0-9]{22}$/;

const REQUIRED = {
  'albums.json': ['id', 'title', 'artist', 'artistId', 'year', 'era', 'albumDNA'],
  'artists.json': ['id', 'name'],
  'eras.json': ['id', 'name', 'period', 'years', 'description', 'color'],
  ...(siteConfig.features.paths ? { 'paths.json': [] } : {}),
  'connections.json': [],
  'historicalEvents.json': [],
};

const PRESENCE_ONLY = [
  'albumsDetail.json',
  'artistsDetail.json',
  'coverManifest.json',
  'recommendations.json',
  'recCoverManifest.json',
];

let failed = false;
const parsed = {};

function load(file) {
  try {
    return JSON.parse(readFileSync(`${dir}/${file}`, 'utf8'));
  } catch (e) {
    console.error(`${file}: unreadable (${e.message})`);
    failed = true;
    return undefined;
  }
}

for (const [file, fields] of Object.entries(REQUIRED)) {
  const json = load(file);
  if (json === undefined) continue;
  parsed[file] = json;
  const items = Array.isArray(json) ? json : [];
  items.forEach((item, i) => {
    for (const f of fields)
      if (item[f] === undefined || item[f] === '') {
        console.error(`${file}[${i}] (${item.id ?? '?'}): missing ${f}`);
        failed = true;
      }
  });
}

for (const file of PRESENCE_ONLY) load(file);

const eras = parsed['eras.json'];
const albums = parsed['albums.json'];
if (Array.isArray(eras) && Array.isArray(albums)) {
  const eraIds = new Set(eras.map(e => e.id));
  for (const a of albums)
    if (!eraIds.has(a.era)) {
      console.error(`albums.json (${a.id}): unknown era ${a.era}`);
      failed = true;
    }
}

if (Array.isArray(albums) && albums.some(a => a.tier !== undefined)) {
  const anchorIds = new Set(albums.filter(a => a.tier === 'anchor').map(a => a.id));
  const covers = load('coverManifest.json') ?? {};
  const factsDir = GEMS_OUT && existsSync(`${GEMS_OUT}/facts`) ? `${GEMS_OUT}/facts` : undefined;
  if (!factsDir) {
    console.error(`albums.json: no verification facts directory for site ${site}`);
    failed = true;
  }
  const factsIdByMaster = new Map();
  if (factsDir && existsSync(`${GEMS_OUT}/field_resolutions.json`)) {
    const resolutions = JSON.parse(readFileSync(`${GEMS_OUT}/field_resolutions.json`, 'utf8'));
    for (const [factsId, r] of Object.entries(resolutions))
      if (r.discogs_master_id) factsIdByMaster.set(r.discogs_master_id, factsId);
  }
  for (const a of albums) {
    if (a.tier !== 'pick' && a.tier !== 'anchor') {
      console.error(`albums.json (${a.id}): tier must be pick or anchor`);
      failed = true;
    }
    if (a.tier !== 'pick') continue;
    for (const f of ['spotifyUrl', 'country', 'region'])
      if (!a[f]) {
        console.error(`albums.json (${a.id}): pick missing ${f}`);
        failed = true;
      }
    if (!SPOTIFY_ALBUM.test(a.spotifyUrl ?? '')) {
      console.error(`albums.json (${a.id}): pick without a direct Spotify album URL`);
      failed = true;
    }
    if (!(a.coverUrl in covers)) {
      console.error(`albums.json (${a.id}): pick without a cover manifest entry`);
      failed = true;
    }
    if (!Number.isInteger(a.discogsMasterId) || a.discogsMasterId <= 0) {
      console.error(`albums.json (${a.id}): pick without a positive discogsMasterId`);
      failed = true;
    } else if (factsDir) {
      const factsId = factsIdByMaster.get(a.discogsMasterId) ?? a.discogsMasterId;
      const file = `${factsDir}/${factsId}.json`;
      const facts = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : undefined;
      if (facts?.status !== 'ok') {
        console.error(`albums.json (${a.id}): pick without an ok verification facts file (${file})`);
        failed = true;
      } else if (!(facts.sources ?? []).some(src => src.url && !src.url.includes('discogs.com'))) {
        console.error(`albums.json (${a.id}): pick without a written source besides Discogs`);
        failed = true;
      }
    }
    for (const link of a.anchors ?? [])
      if (!anchorIds.has(link.id) || !link.note) {
        console.error(`albums.json (${a.id}): anchor ${link.id} is not an anchor album or has no note`);
        failed = true;
      }
  }

  const pickIds = new Set(albums.filter(a => a.tier === 'pick').map(a => a.id));
  for (const path of siteConfig.features.paths ? (parsed['paths.json']?.paths ?? []) : []) {
    const [first, ...rest] = path.albumIds;
    if (!anchorIds.has(first) || rest.some(id => !pickIds.has(id))) {
      console.error(`paths.json (${path.id}): must start from an anchor and continue with picks`);
      failed = true;
    }
  }
  const recs = load('recommendations.json');
  for (const shelf of recs?.shelves ?? [])
    for (const id of shelf.items)
      if (!pickIds.has(recs.albums[id]?.catalogId)) {
        console.error(`recommendations.json (${shelf.id}): ${id} is not a pick`);
        failed = true;
      }
}

process.exit(failed ? 1 : 0);
