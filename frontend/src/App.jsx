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

export default function App() {
  return (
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
  );
}
