import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { Empty, ErrorBox, Loading } from '../components/State.jsx';
import { useAsync, useTitle } from '../hooks/useAsync.js';

export default function Tours() {
  useTitle('Virtual tours');
  const { data, loading, error, reload } = useAsync(() => api.tours(), []);
  return (
    <div className="wrap page">
      <h1>Virtual tours</h1>
      <p className="lead lead--dark">Each tour is a 3D gallery. Move close to a frame to read about it.</p>
      {loading && <Loading label="Loading tours" />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && (data.length ? (
        <div className="grid">
          {data.map((t) => (
            <Link key={t.tour_id} to={`/tours/${t.tour_id}`} className="tour-card">
              <h3>{t.title}</h3>
              <p>{t.description}</p>
              <span className="muted">{t.exhibit_count} {t.exhibit_count === 1 ? 'exhibit' : 'exhibits'}</span>
            </Link>
          ))}
        </div>
      ) : <Empty>No tours are published yet.</Empty>)}
    </div>
  );
}
