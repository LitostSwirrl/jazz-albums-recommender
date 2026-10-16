import type { SiteConfig } from '../../types/site';

export const siteConfig: SiteConfig = {
  id: 'funk',
  name: 'Fatback',
  tagline: 'Funk & Soul Records Worth Finding',
  url: 'https://fatback-funk.web.app',
  sisterSite: { name: 'Smack Cats', url: 'https://smack-cats-jazz.web.app' },
  seoDescription:
    '130 lesser-known funk and soul records from 22 countries, each with a sourced note, a tracklist and a Spotify link.',
  themeColor: '#1c1410',
  loadingTextColor: '#b39a7e',
  fontsHref:
    'https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;600;700;800&family=Hanken+Grotesk:wght@300;400;500;600&family=IBM+Plex+Mono:wght@400;700&display=swap',
  fallbackColors: [
    '#5c3a21', '#7a4a24', '#985a26', '#b56d28',
    '#c98634', '#d9a04a', '#c2762f', '#8a5527',
  ],
  features: { connections: false, historicalEvents: false, discover: true, referencePages: false, paths: true, anchorsBrowsable: false },
  analyticsWebsiteId: '',
  copy: {
    homeTitle: 'Funk Records Worth Finding',
    homeDescription: '130 lesser-known funk and soul records from 22 countries.',
    albumsPageTitle: 'Funk & Soul Picks',
    albumsHeading: 'The Picks',
    albumsDescriptionSuffix: 'lesser-known funk and soul records from 22 countries.',
    artistsPageTitle: 'Funk Artists',
    artistsDescriptionSuffix: 'funk and soul artists across all eras.',
    erasPageTitle: 'Funk Eras',
    erasDescription: '6 funk eras from the late 1950s to present.',
    timelinePageTitle: 'Funk Timeline',
    timelineHeading: 'Funk Through Time',
    timelineDescription:
      'Follow the groove from soul-jazz organ trios to the new pocket. Every era kept the rhythm section out front and rebuilt what sat on top of it.',
    keyTracksHeading: 'Tracks',
    eraTransitions: [
      {
        label: 'Soul-Jazz Roots → Classic Funk',
        note: 'Organ trios and house bands built the vocabulary; James Brown stripped it down to a one-chord vamp with everything landing on the first beat.',
        accent: 'coral',
      },
      {
        label: 'Classic Funk → Jazz-Funk',
        note: 'Jazz players took the backbeat, plugged in Rhodes, clavinet and synthesizers, and kept the solos.',
        accent: 'teal',
      },
      {
        label: 'Jazz-Funk → P-Funk & Boogie',
        note: 'George Clinton built funk a mythology; by the 1980s synthesizers and drum machines carried the same groove onto the dance floor.',
        accent: 'teal',
      },
      {
        label: 'P-Funk & Boogie → Rare Groove & The New Pocket',
        note: 'London DJs and hip-hop producers dug the old records back up, and a generation of bands started cutting new ones to tape.',
        accent: 'coral',
      },
    ],
    contextPageTitle: 'Funk & Society',
    contextDescription:
      'How funk and soul ran alongside civil rights, city politics, the record business, and the studio technology that changed how records got made.',
    eventConnectionLabel: 'Funk Connection',
    pathsDescription:
      'Listening routes that start from a well-known album and follow shared players, studios and labels to lesser-known records.',
    influenceDescription:
      'Trace influence paths between funk and soul musicians. Discover how bands and rhythm sections shaped each other across generations.',
    noPathNote: 'They may be from unrelated funk traditions.',
    defaultGenreLabel: 'Funk',
  },
};
