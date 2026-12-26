<<<<<<< HEAD
import { lazy, Suspense } from 'react';
import { Route, Routes } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import { Loading } from './components/State.jsx';
import Explore from './pages/Explore.jsx';
import Home from './pages/Home.jsx';
import NotFound from './pages/NotFound.jsx';
import Restore from './pages/Restore.jsx';
import SiteDetail from './pages/SiteDetail.jsx';
import Tours from './pages/Tours.jsx';

const TourViewer = lazy(() => import('./pages/TourViewer.jsx'));
=======
import { useCallback, useMemo, useState } from 'react';
import Footer from './components/Footer.jsx';
import HeritageInfoSection from './components/HeritageInfoSection.jsx';
import HeroSection from './components/HeroSection.jsx';
import Navbar from './components/Navbar.jsx';
import RestorationSection from './components/RestorationSection.jsx';
import VirtualTourSection from './components/VirtualTourSection.jsx';
import { useTitle } from './hooks/useAsync.js';
>>>>>>> origin/main

export default function App() {
  useTitle();
  const [restorationJob, setRestorationJob] = useState(null);
  const [manualMonument, setManualMonument] = useState(null);
  const [activeTourId, setActiveTourId] = useState(null);

  const handleJobUpdate = useCallback((job) => {
    setRestorationJob(job);
    if (!job || job.status === 'queued') {
      setManualMonument(null);
      setActiveTourId(null);
    }
  }, []);

  const resolvedMonument = useMemo(() => {
    if (manualMonument) {
      return { ...manualMonument, source: 'manual', uncertain: false };
    }
    if (restorationJob?.status === 'done' && !restorationJob.is_demo && restorationJob.artifact) {
      const confidence = restorationJob.recognition?.confidence ?? 0;
      return {
        artifact: restorationJob.artifact,
        site: restorationJob.site,
        tours: restorationJob.tours || [],
        source: 'auto',
        confidence,
        uncertain: confidence < 0.5,
      };
    }
    return null;
  }, [manualMonument, restorationJob]);

  const handleSelectManualMonument = useCallback((selection) => {
    setManualMonument(selection);
    setActiveTourId(null);
  }, []);

  const handleClearManualMonument = useCallback(() => {
    setManualMonument(null);
    setActiveTourId(null);
  }, []);

  return (
<<<<<<< HEAD
    <Suspense fallback={<div className="wrap page"><Loading /></div>}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="restore" element={<Restore />} />
          <Route path="explore" element={<Explore />} />
          <Route path="explore/:id" element={<SiteDetail />} />
          <Route path="tours" element={<Tours />} />
          <Route path="tours/:id" element={<TourViewer />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </Suspense>
=======
    <div className="page-shell">
      <a className="skip" href="#main">Skip to content</a>
      <Navbar />
      <main id="main">
        <HeroSection />
        <RestorationSection onJobUpdate={handleJobUpdate} />
        <HeritageInfoSection
          restorationJob={restorationJob}
          resolvedMonument={resolvedMonument}
          onSelectManualMonument={handleSelectManualMonument}
          onClearManualMonument={handleClearManualMonument}
          onExploreTour={setActiveTourId}
        />
        <VirtualTourSection
          resolvedMonument={resolvedMonument}
          activeTourId={activeTourId}
          onSelectTour={setActiveTourId}
        />
      </main>
      <Footer />
    </div>
>>>>>>> origin/main
  );
}
