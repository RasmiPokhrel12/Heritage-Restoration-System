import { useState } from 'react';
import { api } from '../api/client.js';
import { useTitle } from '../hooks/useAsync.js';

export default function Feedback() {
  useTitle('Feedback');
  const [form, setForm] = useState({ name: '', email: '', rating: 0, message: '' });
  const [state, setState] = useState({ busy: false, error: null, sent: false });
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    if (!form.rating) return setState({ busy: false, error: 'Choose a rating from 1 to 5.', sent: false });
    setState({ busy: true, error: null, sent: false });
    try { await api.sendFeedback({ ...form, rating: Number(form.rating) }); setState({ busy: false, error: null, sent: true }); }
    catch (err) { setState({ busy: false, error: err.message, sent: false }); }
  };

  if (state.sent) return (
    <div className="wrap page prose"><h1>Thank you</h1><p>Your feedback was sent to the project team.</p></div>
  );
  return (
    <div className="wrap page">
      <h1>Send feedback</h1>
      <form className="form" onSubmit={submit} noValidate>
        <fieldset className="rating">
          <legend>How was your experience?</legend>
          {[1, 2, 3, 4, 5].map((n) => (
            <label key={n}><input type="radio" name="rating" value={n} checked={Number(form.rating) === n} onChange={set('rating')} /><span>{n}</span></label>
          ))}
        </fieldset>
        <label className="field"><span>Your message</span>
          <textarea rows="5" value={form.message} onChange={set('message')} required minLength={3} maxLength={2000} /></label>
        <div className="form__two">
          <label className="field"><span>Name (optional)</span><input value={form.name} onChange={set('name')} autoComplete="name" /></label>
          <label className="field"><span>Email (optional)</span><input type="email" value={form.email} onChange={set('email')} autoComplete="email" /></label>
        </div>
        {state.error && <p className="msg msg--error" role="alert">{state.error}</p>}
        <button className="btn btn--primary" disabled={state.busy}>{state.busy ? 'Sending…' : 'Send feedback'}</button>
      </form>
    </div>
  );
}
