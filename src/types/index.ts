export type EraId =
  | 'early-jazz'
  | 'swing'
  | 'bebop'
  | 'cool-jazz'
  | 'hard-bop'
  | 'free-jazz'
  | 'fusion'
  | 'contemporary';

export interface Era {
  id: EraId;
  name: string;
  shortName?: string;
  period: string;
  years: [number, number];
  description: string;
  characteristics: string[];
  keyArtists: string[];
  color: string;
}

export interface Artist {
  id: string;
  name: string;
  birthYear: number;
  deathYear?: number;
  instruments: string[];
  eras: EraId[];
  influences: string[];
  influencedBy: string[];
  keyAlbums: string[];
  imageUrl?: string;
}

// Heavy, detail-page-only fields. Loaded lazily via artistsDetail.json (Artist route only).
export interface ArtistDetail {
  bio: string;
  wikipedia?: string | null;
}

export type ConnectionSourceType = 'wikipedia' | 'allmusic' | 'book' | 'interview' | 'liner-notes';

export interface ConnectionSource {
  type: ConnectionSourceType;
  url?: string;
  title?: string;
  quote?: string;
}

export interface ArtistConnection {
  from: string;
  to: string;
  explanation: string;
  sources: ConnectionSource[];
  verified: boolean;
}

export interface CriticReview {
  quote: string;
  source: string;
  author?: string;
  rating?: number;
  url?: string;
}

export interface Album {
  id: string;
  title: string;
  artist: string;
  artistId: string;
  secondaryArtistIds?: string[];
  year: number;
  label: string;
  era: EraId;
  genres: string[];
  albumDNA: string;
  coverUrl?: string;
  spotifyUrl?: string;
  appleMusicUrl?: string;
  youtubeMusicUrl?: string;
  youtubeUrl?: string;
  tier?: 'pick' | 'anchor';
  country?: string;
  region?: string;
  anchors?: AnchorLink[];
  discogsMasterId?: number;
}

export interface AnchorLink {
  id: string;
  note: string;
}

// Heavy, detail-page-only fields. Loaded lazily via albumsDetail.json (Album route only).
export interface AlbumDetail {
  keyTracks?: string[];
  wikipedia?: string | null;
  reviews?: CriticReview[];
}


export type HistoricalEventCategory =
  | 'civil-rights'
  | 'economics'
  | 'politics'
  | 'technology'
  | 'globalization';

export interface HistoricalEvent {
  id: string;
  title: string;
  year: number;
  endYear?: number;
  category: HistoricalEventCategory;
  description: string;
  jazzConnection: string;
  era: EraId;
  relatedArtistIds?: string[];
  relatedAlbumIds?: string[];
  source?: string;
}

// Curated, opinionated listening routes ("the agenda"). See src/data/paths.json.
export interface CuratedPath {
  id: string;
  title: string;
  subtitle: string;
  rationale: string;
  forThePlayer: string;
  albumIds: string[];
}

export interface PathsData {
  agenda: string;
  paths: CuratedPath[];
}

// Output of the recommendations pipeline. See src/data/recommendations.json.
export interface RecReason {
  type: string;
  detail: string;
  src: string;
  ref: string;
}

// Every field below is always present in the baked JSON. Where the pipeline has
// no value it writes null, never omits the key -- so these are `| null`, not
// optional. Declaring them optional invites `if (album.catalogId !== undefined)`,
// which TypeScript accepts and which is true for null, giving a /album/null link.
// The JSON also carries a `badges` object; it is deliberately not declared,
// because the /discover spec puts per-source badges out of scope and nothing may
// render them yet.
export interface RecAlbum {
  id: string;
  title: string;
  artist: string;
  year: number | null;
  coverUrl: string | null;
  inCatalog: boolean;
  catalogId: string | null;
  spotifyUrl: string;
  score: number;
  reasons: RecReason[];
}

export interface RecShelf {
  id: string;
  title: string;
  blurb: string;
  type: string;
  items: string[];
}

export interface RecommendationsData {
  generated: string;
  topPicks: string[];
  shelves: RecShelf[];
  albums: Record<string, RecAlbum>;
}
