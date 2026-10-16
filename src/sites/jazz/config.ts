import type { SiteConfig } from '../../types/site';

export const siteConfig: SiteConfig = {
  id: 'jazz',
  name: 'Smack Cats',
  tagline: 'Jazz Albums Worth Finding',
  url: 'https://smack-cats-jazz.web.app',
  sisterSite: { name: 'Fatback', url: 'https://fatback-funk.web.app' },
  seoDescription:
    '255 highly rated, little-known jazz albums from 21 countries, each with a sourced note, a tracklist and a Spotify link.',
  themeColor: '#1a1917',
  loadingTextColor: '#9a9590',
  fontsHref:
    'https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=Inter:wght@300;400;500;600&family=JetBrains+Mono:wght@400;700&display=swap',
  fallbackColors: [
    '#6b6358', '#7a7168', '#897f75', '#988d83',
    '#a79b90', '#b6a99d', '#c5b8ab', '#d4c7b9',
  ],
  features: {
    connections: false,
    historicalEvents: false,
    discover: true,
    referencePages: false,
    paths: false,
    anchorsBrowsable: true,
  },
  analyticsWebsiteId: '64877654-bcc7-40f4-a769-e8744a6c519a',
  copy: {
    homeTitle: 'Jazz Worth Finding',
    homeDescription: '255 jazz albums with strong ratings and small followings, from 21 countries.',
    albumsPageTitle: 'Jazz Gems',
    albumsHeading: 'Albums',
    albumsDescriptionSuffix: 'jazz albums.',
    artistsPageTitle: 'Jazz Artists',
    artistsDescriptionSuffix: 'jazz artists across all eras.',
    erasPageTitle: 'Jazz Eras',
    erasDescription: '8 jazz eras from the 1900s to present.',
    timelinePageTitle: 'Jazz Timeline',
    timelineHeading: 'Jazz Through Time',
    timelineDescription:
      'Explore a century of jazz evolution from New Orleans to the present day. Discover how each era built on what came before while pushing music into new territory.',
    keyTracksHeading: 'Key Tracks',
    eraTransitions: [
      {
        label: 'Early Jazz → Swing',
        note: 'New Orleans pioneers created the vocabulary; big bands scaled it up for dance halls.',
        accent: 'coral',
      },
      {
        label: 'Swing → Bebop',
        note: 'Young rebels turned dance music into art music, emphasizing virtuosity and complexity.',
        accent: 'teal',
      },
      {
        label: 'Bebop → Cool/Hard Bop',
        note: 'Two paths diverged: West Coast cool sophistication vs. East Coast blues-drenched intensity.',
        accent: 'teal',
      },
      {
        label: 'Hard Bop → Free Jazz',
        note: 'The ultimate rebellion: abandoning chord changes entirely for pure expression.',
        accent: 'coral',
      },
    ],
    contextPageTitle: 'Jazz & Society',
    contextDescription:
      'Explore the interweaving of jazz music with civil rights, politics, economics, technology, and globalization. A parallel timeline of music and history.',
    eventConnectionLabel: 'Jazz Connection',
    pathsDescription:
      'Opinionated listening routes through jazz, built for players: a guitar lineage, the records that broke the language, late-night tone, groove, the avant-garde leap, and where to start tonight.',
    influenceDescription:
      'Trace influence paths between jazz musicians. Discover how artists shaped each other across generations.',
    noPathNote: 'They may be from unrelated jazz traditions.',
    defaultGenreLabel: 'Jazz',
  },
};
