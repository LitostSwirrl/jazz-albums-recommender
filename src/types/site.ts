export interface SiteFeatures {
  connections: boolean;
  historicalEvents: boolean;
  discover: boolean;
  referencePages: boolean;
  paths: boolean;
  anchorsBrowsable: boolean;
}

export interface EraTransition {
  label: string;
  note: string;
  accent: 'coral' | 'teal';
}

export interface SiteCopy {
  homeTitle: string;
  homeDescription: string;
  albumsPageTitle: string;
  albumsHeading: string;
  albumsDescriptionSuffix: string;
  artistsPageTitle: string;
  artistsDescriptionSuffix: string;
  erasPageTitle: string;
  erasDescription: string;
  timelinePageTitle: string;
  timelineHeading: string;
  timelineDescription: string;
  keyTracksHeading: string;
  eraTransitions: EraTransition[];
  contextPageTitle: string;
  contextDescription: string;
  eventConnectionLabel: string;
  pathsDescription: string;
  influenceDescription: string;
  noPathNote: string;
  defaultGenreLabel: string;
}

export interface SisterSite {
  name: string;
  url: string;
}

export interface SiteConfig {
  id: string;
  name: string;
  tagline: string;
  url: string;
  sisterSite?: SisterSite;
  seoDescription: string;
  themeColor: string;
  loadingTextColor: string;
  fontsHref: string;
  fallbackColors: string[];
  features: SiteFeatures;
  analyticsWebsiteId: string;
  copy: SiteCopy;
}
