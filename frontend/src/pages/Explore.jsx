import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import SiteCard from '../components/SiteCard.jsx';
import { Empty, ErrorBox, Loading } from '../components/State.jsx';
import { useAsync, useTitle } from '../hooks/useAsync.js';

export default function Explore() {
  useTitle('Explore sites');
  const [q, setQ] = useState('');
  const [debounced, setDebounced] = useState('');
  useEffect(() => { const t = setTimeout(() => setDebounced(q.trim()), 250); return () => clearTimeout(t); }, [q]);
  const { data, loading, error, reload } = useAsync(() => api.sites(debounced), [debounced]);

  return (
    <div className="wrap page">
      <h1>Explore heritage sites</h1>
      <div className="search">
        <label htmlFor="q" className="sr-only">Search sites</label>
        <input id="q" type="search" placeholder="Search by name or place" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      {loading && !data && <Loading label="Loading sites" />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && (data.length
        ? <div className="grid">{data.map((s) => <SiteCard key={s.site_id} site={s} />)}</div>
        : <Empty>No sites match "{debounced}". Try a shorter search.</Empty>)}
    </div>
  );
}
