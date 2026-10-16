import { Link } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { SearchBar } from './SearchBar';
import { siteConfig } from '@site/config';

const [brandLead, ...brandRest] = siteConfig.name.split(' ');

const NAV_LINKS = [
  { to: '/', label: 'Home', reference: false },
  { to: '/artists', label: 'Artists', reference: true },
  { to: '/albums', label: 'Albums', reference: false },
  { to: '/paths', label: 'Paths', reference: false },
  { to: '/eras', label: 'Eras', reference: true },
  { to: '/timeline', label: 'Timeline', reference: true },
]
  .filter((link) => siteConfig.features.referencePages || !link.reference)
  .filter((link) => siteConfig.features.paths || link.to !== '/paths');

const EXPLORE_LINKS = [
  {
    to: '/influence',
    label: 'Connection Finder',
    subtitle: 'Trace artist influence',
    enabled: siteConfig.features.connections,
  },
  {
    to: '/context',
    label: siteConfig.copy.contextPageTitle,
    subtitle: 'History & context',
    enabled: siteConfig.features.historicalEvents,
  },
].filter((link) => link.enabled);

export function Header() {
  const [showExplore, setShowExplore] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const handleSearchOpenChange = (open: boolean) => {
    if (open) {
      setMobileMenuOpen(false);
      setShowExplore(false);
    }
  };

  // Close mobile menu on escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setMobileMenuOpen(false);
        setShowExplore(false);
      }
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, []);

  return (
    <header className="bg-cream border-b border-border">
      <nav className="max-w-6xl mx-auto px-4 py-5" aria-label="Main navigation">
        <div className="flex items-center justify-between">
          <Link to="/" className="font-display uppercase tracking-[0.2em] text-xl hover:opacity-80 transition-opacity">
            <span className="text-coral font-black">{brandLead}</span>
            {brandRest.length > 0 && (
              <span className="text-charcoal font-bold ml-1">{brandRest.join(' ')}</span>
            )}
          </Link>
          {siteConfig.sisterSite && (
            <a
              href={siteConfig.sisterSite.url}
              className="hidden lg:inline-flex items-center gap-1 ml-4 mr-auto px-2.5 py-1 rounded-full border border-border text-warm-gray hover:text-coral hover:border-coral transition-colors text-xs font-mono uppercase tracking-widest"
            >
              {siteConfig.sisterSite.name}
              <span aria-hidden="true">&#8599;</span>
            </a>
          )}

          {/* Desktop nav */}
          <div className="hidden lg:flex gap-8 items-center">
            {NAV_LINKS.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className="relative text-warm-gray hover:text-charcoal transition-colors text-sm tracking-wide uppercase after:absolute after:bottom-[-4px] after:left-0 after:w-0 after:h-[2px] after:bg-coral after:transition-all after:duration-300 hover:after:w-full"
              >
                {link.label}
              </Link>
            ))}
            {EXPLORE_LINKS.length > 0 && (
            <div className="relative">
              <button
                onClick={() => setShowExplore(!showExplore)}
                onBlur={() => setTimeout(() => setShowExplore(false), 150)}
                onKeyDown={(e) => e.key === 'Escape' && setShowExplore(false)}
                aria-expanded={showExplore}
                aria-haspopup="menu"
                aria-controls="explore-menu"
                className="text-coral hover:text-coral/80 transition-colors flex items-center gap-1 text-sm tracking-wide uppercase focus:outline-none focus:ring-2 focus:ring-coral focus:ring-offset-2 focus:ring-offset-cream rounded"
              >
                Explore
                <svg className={`w-3.5 h-3.5 transition-transform duration-200 ${showExplore ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>
              {showExplore && (
                <div
                  id="explore-menu"
                  role="menu"
                  className="absolute right-0 mt-3 w-52 rounded-lg overflow-hidden bg-surface border border-border shadow-elevated z-50"
                >
                  {EXPLORE_LINKS.map((link) => (
                    <Link
                      key={link.to}
                      to={link.to}
                      role="menuitem"
                      className="block px-4 py-3 text-charcoal hover:text-coral hover:bg-border/30 transition-colors focus:outline-none focus:bg-border/30"
                    >
                      <div className="font-medium text-sm">{link.label}</div>
                      <div className="text-xs text-warm-gray mt-0.5">{link.subtitle}</div>
                    </Link>
                  ))}
                </div>
              )}
            </div>
            )}
            <SearchBar onOpenChange={handleSearchOpenChange} forceClose={mobileMenuOpen} />
          </div>

          {/* Search (mobile) + hamburger */}
          <div className="flex lg:hidden items-center gap-2">
            <SearchBar onOpenChange={handleSearchOpenChange} forceClose={mobileMenuOpen} />
            <button
              className="lg:hidden p-2 text-warm-gray hover:text-coral focus:outline-none focus:ring-2 focus:ring-coral rounded"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              aria-expanded={mobileMenuOpen}
              aria-controls="mobile-menu"
              aria-label={mobileMenuOpen ? 'Close menu' : 'Open menu'}
            >
              {mobileMenuOpen ? (
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              ) : (
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                </svg>
              )}
            </button>
          </div>
        </div>

        {/* Mobile menu — full-screen overlay */}
        {mobileMenuOpen && (
          <div
            id="mobile-menu"
            className="lg:hidden fixed inset-0 top-[65px] bg-cream z-50 px-6 py-8"
          >
            <div className="flex flex-col space-y-1">
              {NAV_LINKS.map((link) => (
                <Link
                  key={link.to}
                  to={link.to}
                  onClick={() => setMobileMenuOpen(false)}
                  className="text-charcoal hover:text-coral transition-colors py-3 text-2xl font-display tracking-wide border-b border-border"
                >
                  {link.label}
                </Link>
              ))}
              {EXPLORE_LINKS.length > 0 && (
              <div className="pt-4 mt-2">
                <p className="text-xs text-warm-gray uppercase tracking-widest mb-3 font-mono">Explore</p>
                {EXPLORE_LINKS.map((link) => (
                  <Link
                    key={link.to}
                    to={link.to}
                    onClick={() => setMobileMenuOpen(false)}
                    className="block text-coral hover:text-coral/80 transition-colors py-3 text-lg font-heading"
                  >
                    {link.label}
                  </Link>
                ))}
              </div>
              )}
              {siteConfig.sisterSite && (
                <div className="pt-4 mt-2">
                  <p className="text-xs text-warm-gray uppercase tracking-widest mb-3 font-mono">Switch scene</p>
                  <a
                    href={siteConfig.sisterSite.url}
                    className="inline-flex items-center gap-1 text-charcoal hover:text-coral transition-colors py-3 text-lg font-heading"
                  >
                    {siteConfig.sisterSite.name}
                    <span aria-hidden="true">&#8599;</span>
                  </a>
                </div>
              )}
            </div>
          </div>
        )}
      </nav>
    </header>
  );
}
