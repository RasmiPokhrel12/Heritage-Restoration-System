import { Link, useParams } from 'react-router-dom';
import { api, media } from '../api/client.js';
import ArtifactCard from '../components/ArtifactCard.jsx';
import { ErrorBox, Loading } from '../components/State.jsx';
import { useAsync, useTitle } from '../hooks/useAsync.js';

export default function SiteDetail() {
  const { id } = useParams();
  const { data: site, loading, error, reload } = useAsync(() => api.site(id), [id]);
  useTitle(site?.name);
  if (loading) return <div className="wrap page"><Loading label="Loading site" /></div>;
  if (error) return <div className="wrap page"><ErrorBox error={error} onRetry={reload} /><Link to="/explore" className="textlink">Back to all sites</Link></div>;
  return (
    <div className="wrap page">
      <Link to="/explore" className="textlink">All sites</Link>
      <div className="sitehead">
        {site.cover_url && <img src={media(site.cover_url)} alt={`${site.name}`} />}
        <div>
          <h1>{site.name}</h1>
          <p className="muted">{site.location}{site.period ? `. ${site.period}` : ''}</p>
          <p>{site.description}</p>
          <div className="row">
            {site.tours.map((t) => <Link key={t.tour_id} to={`/tours/${t.tour_id}`} className="btn btn--primary">Enter {t.title}</Link>)}
            <Link to="/restore" className="btn btn--ghost">Restore a photo</Link>
          </div>
        </div>
      </div>
      <h2>Monuments and objects</h2>
      {site.artifacts.length ? <div className="stack">{site.artifacts.map((a) => <ArtifactCard key={a.artifact_id} artifact={a} />)}</div>
        : <p className="muted">No records have been added for this site yet.</p>}
    </div>
  );
}
