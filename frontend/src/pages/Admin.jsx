import { useMemo, useState } from 'react';
import { api } from '../api/client.js';
import ResourceManager from '../components/ResourceManager.jsx';
import { ErrorBox, Loading } from '../components/State.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useAsync, useTitle } from '../hooks/useAsync.js';
import { formatDate, pct, prettyLabel } from '../utils.js';

const TABS = [['overview', 'Overview'], ['sites', 'Sites'], ['artifacts', 'Artifacts'], ['tours', 'Tours'], ['feedback', 'Feedback']];

function Overview() {
  const stats = useAsync(() => api.stats(), []);
  const ai = useAsync(() => api.aiStatus(), []);
  const jobs = useAsync(() => api.adminRestorations(), []);
  if (stats.loading) return <Loading />;
  if (stats.error) return <ErrorBox error={stats.error} onRetry={stats.reload} />;
  const s = stats.data;
  const cards = [['Sites', s.sites], ['Artifact records', s.artifacts], ['Tours', s.tours], ['Restorations', s.restorations], ['Feedback', s.feedback], ['Average rating', s.average_rating ?? 'None yet']];
  return (
    <>
      <div className="stats">{cards.map(([k, v]) => <div key={k} className="stat"><span className="stat__v">{v}</span><span>{k}</span></div>)}</div>
      {ai.data && (
        <section>
          <h2 className="h3">AI models</h2>
          <ul className="chips">{Object.entries(ai.data.components).map(([k, v]) => <li key={k} className={v === 'real' ? 'chip chip--ok' : 'chip'}>{prettyLabel(k)}: {v}</li>)}</ul>
          <p className="muted">
            {ai.data.ready
              ? 'Required model assets are present. Model load is verified during image processing.'
              : `Not ready for real processing: ${ai.data.missing.join(', ')}. See docs/AI_INTEGRATION.md.`}
          </p>
        </section>
      )}
      <section>
        <h2 className="h3">Recent restorations</h2>
        {jobs.data && (jobs.data.length ? (
          <div className="tablewrap"><table className="table">
            <thead><tr><th>When</th><th>Status</th><th>Recognised as</th><th>Confidence</th><th>Damage</th></tr></thead>
            <tbody>{jobs.data.slice(0, 10).map((j) => (
              <tr key={j.job_id}><td>{formatDate(j.created_at)}</td><td>{j.status}</td>
                <td>{j.recognition ? prettyLabel(j.recognition.label) : 'None'}</td>
                <td>{j.recognition ? pct(j.recognition.confidence) : 'None'}</td>
                <td>{j.damage_ratio != null ? pct(j.damage_ratio, 1) : 'None'}</td></tr>))}</tbody>
          </table></div>) : <p className="muted">No images have been restored yet.</p>)}
      </section>
    </>
  );
}

export default function Admin() {
  useTitle('Admin');
  const { logout } = useAuth();
  const [tab, setTab] = useState('overview');
  const sites = useAsync(() => api.sites(), []);
  const labels = useAsync(() => api.aiLabels(), []);

  const siteOptions = useMemo(() => (sites.data || []).map((s) => ({ value: s.site_id, label: s.name })), [sites.data]);
  const labelOptions = useMemo(() => (labels.data || []).map((l) => ({ value: l.label, label: `${prettyLabel(l.label)}${l.used ? ' (already linked)' : ''}` })), [labels.data]);
  const num = (v) => (v === '' || v == null ? null : Number(v));

  const siteCfg = {
    noun: 'site', idKey: 'site_id', load: () => api.sites(), service: api.adminSites,
    columns: [{ key: 'name', label: 'Name' }, { key: 'location', label: 'Location' }, { key: 'period', label: 'Period' }, { key: 'artifact_count', label: 'Records' }],
    fields: [
      { name: 'name', label: 'Name', required: true }, { name: 'location', label: 'Location' }, { name: 'period', label: 'Period' },
      { name: 'description', label: 'Description', type: 'textarea' }, { name: 'cover_image', label: 'Cover image', type: 'image' },
    ],
    blank: () => ({ name: '', location: '', period: '', description: '', cover_image: null }),
    toPayload: (d) => ({ name: d.name, location: d.location, period: d.period, description: d.description, cover_image: d.cover_image || null }),
  };
  const artifactCfg = {
    noun: 'artifact', idKey: 'artifact_id', load: () => api.artifacts(), service: api.adminArtifacts,
    columns: [{ key: 'name', label: 'Name' }, { key: 'category', label: 'Category' }, { key: 'site_name', label: 'Site' }, { key: 'class_label', label: 'AI class', render: (r) => (r.class_label ? prettyLabel(r.class_label) : 'Not linked') }],
    fields: [
      { name: 'name', label: 'Name', required: true },
      { name: 'site_id', label: 'Site', type: 'select', options: siteOptions },
      { name: 'class_label', label: 'AI class this record belongs to', type: 'select', options: labelOptions, help: 'The recognizer returns a class; this link decides which record is shown.' },
      { name: 'category', label: 'Category', type: 'select', options: [{ value: 'Artifact', label: 'Artifact' }, { value: 'Monument', label: 'Monument' }] },
      { name: 'historical_period', label: 'Historical period' }, { name: 'location', label: 'Location' }, { name: 'architectural_style', label: 'Architectural style' },
      { name: 'cultural_significance', label: 'Cultural significance', type: 'textarea' }, { name: 'historical_background', label: 'Historical background', type: 'textarea' },
    ],
    blank: () => ({ name: '', site_id: '', class_label: '', category: 'Artifact', historical_period: '', location: '', architectural_style: '', cultural_significance: '', historical_background: '' }),
    toPayload: (d) => ({ ...d, site_id: num(d.site_id), class_label: d.class_label || null }),
  };
  const tourCfg = {
    noun: 'tour', idKey: 'tour_id', load: () => api.adminTours.list(), service: api.adminTours,
    columns: [{ key: 'title', label: 'Title' }, { key: 'site_name', label: 'Site' }, { key: 'published', label: 'Published', render: (r) => (r.published ? 'Yes' : 'No') }, { key: 'exhibit_count', label: 'Exhibits' }],
    fields: [
      { name: 'title', label: 'Title', required: true }, { name: 'site_id', label: 'Site', type: 'select', required: true, options: siteOptions },
      { name: 'description', label: 'Description', type: 'textarea' }, { name: 'published', label: 'Published', type: 'checkbox' },
      { name: 'exhibits', label: 'Exhibits', type: 'exhibits', help: 'Restored images that visitors choose to share are added automatically.' },
    ],
    blank: () => ({ title: '', site_id: '', description: '', published: true, exhibits: [] }),
    toDraft: (r) => ({ ...r, exhibits: r.exhibits.filter((e) => e.source === 'curated').map((e) => ({ title: e.title, description: e.description, image_path: e.image_path })) }),
    toPayload: (d) => ({ title: d.title, site_id: num(d.site_id), description: d.description, published: d.published, exhibits: d.exhibits.filter((e) => e.title && e.image_path) }),
  };
  const feedbackCfg = {
    noun: 'feedback', idKey: 'feedback_id', load: () => api.adminFeedback.list(), service: api.adminFeedback, readOnly: true,
    columns: [{ key: 'created_at', label: 'Date', render: (r) => formatDate(r.created_at) }, { key: 'rating', label: 'Rating' }, { key: 'message', label: 'Message' }, { key: 'name', label: 'From', render: (r) => r.name || r.email || 'Anonymous' }],
    fields: [], blank: () => ({}),
  };

  return (
    <div className="wrap page page--wide">
      <div className="section__head">
        <h1>Admin dashboard</h1>
        <button className="btn btn--ghost" onClick={logout}>Sign out</button>
      </div>
      <div className="seg seg--wide" role="tablist">
        {TABS.map(([k, label]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}>{label}</button>)}
      </div>
      <div className="admin__body">
        {tab === 'overview' && <Overview />}
        {tab === 'sites' && <ResourceManager key="s" {...siteCfg} />}
        {tab === 'artifacts' && <ResourceManager key="a" {...artifactCfg} />}
        {tab === 'tours' && <ResourceManager key="t" {...tourCfg} />}
        {tab === 'feedback' && <ResourceManager key="f" {...feedbackCfg} />}
      </div>
    </div>
  );
}
