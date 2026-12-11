import { useState } from 'react';
import { api, media } from '../api/client.js';
import { ErrorBox, Loading } from './State.jsx';
import { useAsync } from '../hooks/useAsync.js';

function ImageField({ value, onChange }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const upload = async (file) => {
    if (!file) return;
    setBusy(true); setErr(null);
    try { onChange((await api.uploadImage(file)).path); } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="imgfield">
      {value && <img src={media(`/media/${value}`)} alt="" />}
      <input type="file" accept="image/*" onChange={(e) => upload(e.target.files?.[0])} />
      {busy && <span className="muted">Uploading…</span>}
      {err && <span className="msg msg--error">{err}</span>}
    </div>
  );
}

function ExhibitsField({ value = [], onChange }) {
  const set = (i, patch) => onChange(value.map((x, j) => (j === i ? { ...x, ...patch } : x)));
  return (
    <div className="exeditor">
      {value.map((ex, i) => (
        <div key={i} className="exeditor__row">
          <input placeholder="Exhibit title" value={ex.title} onChange={(e) => set(i, { title: e.target.value })} />
          <textarea rows="2" placeholder="Short description" value={ex.description} onChange={(e) => set(i, { description: e.target.value })} />
          <ImageField value={ex.image_path} onChange={(p) => set(i, { image_path: p })} />
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => onChange(value.filter((_, j) => j !== i))}>Remove exhibit</button>
        </div>
      ))}
      <button type="button" className="btn btn--ghost btn--sm" onClick={() => onChange([...value, { title: '', description: '', image_path: '' }])}>Add exhibit</button>
    </div>
  );
}

function Field({ f, draft, setDraft }) {
  const v = draft[f.name] ?? '';
  const set = (val) => setDraft({ ...draft, [f.name]: val });
  let control;
  switch (f.type) {
    case 'textarea': control = <textarea rows="4" value={v} onChange={(e) => set(e.target.value)} />; break;
    case 'select': control = (
      <select value={v} onChange={(e) => set(e.target.value)} required={f.required}>
        {!f.required && <option value="">None</option>}
        {f.required && <option value="" disabled>Choose…</option>}
        {(f.options || []).map((o) => <option key={o.value} value={o.value} disabled={o.disabled}>{o.label}</option>)}
      </select>); break;
    case 'checkbox': control = <input type="checkbox" checked={!!draft[f.name]} onChange={(e) => set(e.target.checked)} />; break;
    case 'image': control = <ImageField value={draft[f.name]} onChange={set} />; break;
    case 'exhibits': control = <ExhibitsField value={draft[f.name]} onChange={set} />; break;
    default: control = <input value={v} onChange={(e) => set(e.target.value)} required={f.required} />;
  }
  return <label className={`field${f.type === 'checkbox' ? ' field--inline' : ''}`}><span>{f.label}</span>{control}{f.help && <small>{f.help}</small>}</label>;
}

/** Generic admin table + form. Configured per resource from AdminPage. */
export default function ResourceManager({ noun, idKey, load, service, columns, fields, blank, toDraft = (r) => r, toPayload = (d) => d, readOnly = false }) {
  const { data, loading, error, reload } = useAsync(load, []);
  const [editing, setEditing] = useState(null);       // { id|null, draft }
  const [saveError, setSaveError] = useState(null);
  const [busy, setBusy] = useState(false);

  const save = async (e) => {
    e.preventDefault(); setBusy(true); setSaveError(null);
    try {
      const payload = toPayload(editing.draft);
      if (editing.id == null) await service.create(payload); else await service.update(editing.id, payload);
      setEditing(null); reload();
    } catch (x) { setSaveError(x.message); } finally { setBusy(false); }
  };
  const remove = async (row) => {
    if (!window.confirm(`Delete this ${noun}? This cannot be undone.`)) return;
    try { await service.remove(row[idKey]); reload(); } catch (x) { alert(x.message); }
  };

  return (
    <section>
      <div className="section__head">
        <h2 className="h3">{noun[0].toUpperCase() + noun.slice(1)} records</h2>
        {!readOnly && !editing && <button className="btn btn--primary btn--sm" onClick={() => setEditing({ id: null, draft: blank() })}>Add {noun}</button>}
      </div>

      {editing && (
        <form className="form form--card" onSubmit={save}>
          <h3 className="h4">{editing.id == null ? `New ${noun}` : `Edit ${noun}`}</h3>
          {fields.map((f) => <Field key={f.name} f={f} draft={editing.draft} setDraft={(d) => setEditing({ ...editing, draft: d })} />)}
          {saveError && <p className="msg msg--error" role="alert">{saveError}</p>}
          <div className="row">
            <button className="btn btn--primary" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</button>
            <button type="button" className="btn btn--ghost" onClick={() => { setEditing(null); setSaveError(null); }}>Cancel</button>
          </div>
        </form>
      )}

      {loading && !data && <Loading />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && (data.length === 0 ? <p className="muted">Nothing here yet.</p> : (
        <div className="tablewrap">
          <table className="table">
            <thead><tr>{columns.map((c) => <th key={c.key}>{c.label}</th>)}<th><span className="sr-only">Actions</span></th></tr></thead>
            <tbody>
              {data.map((row) => (
                <tr key={row[idKey]}>
                  {columns.map((c) => <td key={c.key}>{c.render ? c.render(row) : row[c.key]}</td>)}
                  <td className="table__actions">
                    {!readOnly && <button className="btn btn--ghost btn--sm" onClick={() => setEditing({ id: row[idKey], draft: toDraft(row) })}>Edit</button>}
                    <button className="btn btn--danger btn--sm" onClick={() => remove(row)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </section>
  );
}
