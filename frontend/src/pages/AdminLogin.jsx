import { useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';
import { useTitle } from '../hooks/useAsync.js';

export default function AdminLogin() {
  useTitle('Admin sign in');
  const { isAdmin, login } = useAuth();
  const nav = useNavigate();
  const from = useLocation().state?.from || '/admin';
  const [f, setF] = useState({ username: '', password: '' });
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);
  if (isAdmin) return <Navigate to={from} replace />;

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await login(f.username, f.password); nav(from, { replace: true }); }
    catch (x) { setErr(x.message); setBusy(false); }
  };
  return (
    <div className="wrap page narrow">
      <h1>Admin sign in</h1>
      <form className="form" onSubmit={submit}>
        <label className="field"><span>Username</span><input value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} autoComplete="username" required /></label>
        <label className="field"><span>Password</span><input type="password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} autoComplete="current-password" required /></label>
        {err && <p className="msg msg--error" role="alert">{err}</p>}
        <button className="btn btn--primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
    </div>
  );
}
