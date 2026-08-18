import { Link } from 'react-router-dom';
import pathsData from '@site/data/paths.json';
import { siteConfig } from '@site/config';
import { SEO } from '../components/SEO';
import { track } from '../utils/analytics';
import type { PathsData } from '../types';

const { agenda, paths } = pathsData as PathsData;

export function Paths() {
  return (
    <div className="max-w-6xl mx-auto px-4 py-12 page-enter">
      <SEO
        title="Paths"
        description={siteConfig.copy.pathsDescription}
      />

      <header className="mb-12 max-w-3xl">
        <p className="text-xs font-mono uppercase tracking-widest text-coral mb-3">The agenda</p>
        <h1 className="text-4xl md:text-5xl font-display uppercase tracking-wide text-charcoal mb-6">
          Paths
        </h1>
        <p className="text-lg text-charcoal/80 leading-relaxed">{agenda}</p>
      </header>

      {paths.length === 0 && (
        <p className="text-warm-gray text-lg">
          The first paths are still being written. Check back soon.
        </p>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {paths.map((path, i) => (
          <Link
            key={path.id}
            to={`/path/${path.id}`}
            onClick={() => track('path_click', { path_id: path.id })}
            className="group block p-6 rounded-lg bg-surface border border-border shadow-card hover:shadow-card-hover hover:border-coral/30 transition-all duration-300"
          >
            <div className="flex items-baseline justify-between mb-3 font-mono text-xs text-warm-gray">
              <span>{String(i + 1).padStart(2, '0')}</span>
              <span>{path.albumIds.length} records</span>
            </div>
            <h2 className="text-2xl font-heading text-charcoal group-hover:text-coral transition-colors mb-1">
              {path.title}
            </h2>
            <p className="text-sm text-coral/80 mb-3 font-mono">{path.subtitle}</p>
            <p className="text-warm-gray leading-relaxed line-clamp-3">{path.rationale}</p>
            <span className="inline-block mt-4 text-coral text-sm group-hover:translate-x-1 transition-transform">
              Follow this path &rarr;
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}
