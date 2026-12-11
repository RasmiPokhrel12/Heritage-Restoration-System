import { Component, lazy, Suspense, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Empty, ErrorBox, Loading } from '../components/State.jsx';
import { useAsync, useTitle } from '../hooks/useAsync.js';

const TourScene = lazy(() => import('../components/TourScene.jsx'));   // three.js is only downloaded when a tour opens

class SceneBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed
      ? <div className="state state--error">The 3D gallery could not start. Your browser may not support WebGL, or an exhibit image failed to load.</div>
      : this.props.children;
  }
}

export default function TourViewer() {
  const { id } = useParams();
  const { data: tour, loading, error, reload } = useAsync(() => api.tour(id), [id]);
  const [index, setIndex] = useState(null);
  useTitle(tour?.title);

  const n = tour?.exhibits.length || 0;
  const step = (d) => setIndex((i) => (n ? ((i ?? (d > 0 ? -1 : 0)) + d + n) % n : null));

  useEffect(() => {
    const onKey = (e) => {
      if (e.target.closest('input,textarea,select')) return;
      if (e.key === 'ArrowRight') step(1);
      if (e.key === 'ArrowLeft') step(-1);
      if (e.key === 'Escape') setIndex(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  if (loading) return <div className="wrap page"><Loading label="Loading tour" /></div>;
  if (error) return <div className="wrap page"><ErrorBox error={error} onRetry={reload} /></div>;
  const current = index != null ? tour.exhibits[index] : null;

  return (
    <div className="wrap page page--wide">
      <Link to="/tours" className="textlink">All tours</Link>
      <h1>{tour.title}</h1>
      {n === 0 ? <Empty>This tour has no exhibits yet.</Empty> : (
        <div className="tour">
          <div className="tour__stage">
            <SceneBoundary>
              <Suspense fallback={<Loading label="Starting 3D gallery" />}>
                <TourScene exhibits={tour.exhibits} index={index} onSelect={setIndex} />
              </Suspense>
            </SceneBoundary>
            <p className="tour__hint">Drag to look around. Scroll to zoom. Click a frame to move closer.</p>
          </div>
          <aside className="tour__panel" aria-label="Exhibit information">
            {current ? (
              <>
                <h2 className="h3">{current.title}</h2>
                <p>{current.description || 'No description has been added for this exhibit.'}</p>
                {current.source === 'restoration' && <p className="muted">A restored image shared by a visitor.</p>}
              </>
            ) : (
              <>
                <h2 className="h3">{tour.site_name}</h2>
                <p>{tour.description}</p>
              </>
            )}
            <div className="row">
              <button className="btn btn--ghost" onClick={() => step(-1)}>Previous</button>
              <button className="btn btn--primary" onClick={() => step(1)}>Next exhibit</button>
              {current && <button className="btn btn--ghost" onClick={() => setIndex(null)}>Overview</button>}
            </div>
            <h3 className="h4">Exhibits</h3>
            <ul className="exlist">
              {tour.exhibits.map((ex, i) => (
                <li key={i}><button className={i === index ? 'is-active' : ''} onClick={() => setIndex(i)}>{ex.title}</button></li>
              ))}
            </ul>
          </aside>
        </div>
      )}
    </div>
  );
}
