import { lazy, Suspense, useEffect } from 'react';
import { HashRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components/layout';
import { LoadingSkeleton } from './components/LoadingSkeleton';
import { ErrorBoundary } from './components/ErrorBoundary';
import { track } from './utils/analytics';
import { siteConfig } from '@site/config';

// Eager load main pages for fast initial navigation
import { Home } from './pages/Home';
import { Albums } from './pages/Albums';
import { Artists } from './pages/Artists';
import { Eras } from './pages/Eras';
import { NotFound } from './pages/NotFound';

// Lazy load detail pages and heavy components
const Era = lazy(() => import('./pages/Era').then(m => ({ default: m.Era })));
const Artist = lazy(() => import('./pages/Artist').then(m => ({ default: m.Artist })));
const Album = lazy(() => import('./pages/Album').then(m => ({ default: m.Album })));
const Timeline = lazy(() => import('./pages/Timeline').then(m => ({ default: m.Timeline })));
const InfluenceGraph = lazy(() => import('./pages/InfluenceGraph').then(m => ({ default: m.InfluenceGraph })));
const ParallelTimeline = lazy(() => import('./pages/ParallelTimeline').then(m => ({ default: m.ParallelTimeline })));
const Paths = lazy(() => import('./pages/Paths').then(m => ({ default: m.Paths })));
const Path = lazy(() => import('./pages/Path').then(m => ({ default: m.Path })));

function App() {
  useEffect(() => {
    const onInstalled = () => track('add_to_homescreen');
    window.addEventListener('appinstalled', onInstalled);
    return () => window.removeEventListener('appinstalled', onInstalled);
  }, []);

  return (
    <ErrorBoundary>
      <HashRouter>
        <Suspense fallback={<LoadingSkeleton />}>
          <Routes>
            <Route element={<Layout />}>
              <Route path="/" element={<Home />} />
              {siteConfig.features.referencePages && (
                <>
                  <Route path="/eras" element={<Eras />} />
                  <Route path="/era/:id" element={<Era />} />
                  <Route path="/artists" element={<Artists />} />
                  <Route path="/artist/:id" element={<Artist />} />
                  <Route path="/timeline" element={<Timeline />} />
                </>
              )}
              <Route path="/albums" element={<Albums />} />
              <Route path="/album/:id" element={<Album />} />
              <Route path="/discover" element={<Navigate to="/" replace />} />
              {siteConfig.features.paths && (
                <>
                  <Route path="/paths" element={<Paths />} />
                  <Route path="/path/:id" element={<Path />} />
                </>
              )}
              {siteConfig.features.connections && (
                <Route path="/influence" element={<InfluenceGraph />} />
              )}
              {siteConfig.features.historicalEvents && (
                <Route path="/context" element={<ParallelTimeline />} />
              )}
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </Suspense>
      </HashRouter>
    </ErrorBoundary>
  );
}

export default App;
