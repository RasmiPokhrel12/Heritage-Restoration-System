/**
 * Single place that talks to the backend.  All pages import `api` from here.
 * Base URLs come from Vite env vars (see .env.example); by default everything is same-origin.
 */
const BASE = import.meta.env.VITE_API_BASE || '/api/v1';
const MEDIA = import.meta.env.VITE_MEDIA_BASE || '';

export const media = (u) => (u ? (/^https?:/.test(u) ? u : MEDIA + u) : null);

const TOKEN_KEY = 'hv_admin_token';
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

function formatDetail(detail) {
  if (!detail) return null;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((d) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ');
  return null;
}

async function request(path, { method = 'GET', json, form, urlencoded, admin = false } = {}) {
  const headers = {};
  let body;
  if (json !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(json); }
  else if (form) body = form;
  else if (urlencoded) body = new URLSearchParams(urlencoded);
  if (admin && tokenStore.get()) headers.Authorization = `Bearer ${tokenStore.get()}`;

  let res;
  try { res = await fetch(BASE + path, { method, headers, body }); }
  catch { throw new ApiError('Cannot reach the server. Check that the backend is running.', 0); }

  if (res.status === 401 && admin) { tokenStore.clear(); window.dispatchEvent(new Event('hv:logout')); }
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try { msg = formatDetail((await res.json()).detail) || msg; } catch { /* body was not JSON */ }
    throw new ApiError(msg, res.status);
  }
  return res.status === 204 ? null : res.json();
}

const crud = (path) => ({
  create: (json) => request(path, { method: 'POST', json, admin: true }),
  update: (id, json) => request(`${path}/${id}`, { method: 'PUT', json, admin: true }),
  remove: (id) => request(`${path}/${id}`, { method: 'DELETE', admin: true }),
});

export const api = {
  // ---- public
  aiStatus: () => request('/ai/status'),
  sites: (q) => request(`/sites${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  site: (id) => request(`/sites/${id}`),
  artifacts: () => request('/artifacts'),
  tours: () => request('/tours'),
  tour: (id) => request(`/tours/${id}`),
  sendFeedback: (json) => request('/feedback', { method: 'POST', json }),

  // ---- restoration (AI pipeline runs behind this)
  startRestoration(file, shareToTour) {
    const form = new FormData();
    form.append('file', file);
    form.append('share_to_tour', shareToTour ? 'true' : 'false');
    return request('/restorations', { method: 'POST', form });
  },
  restoration: (id) => request(`/restorations/${id}`),

  // ---- admin
  login: async (username, password) => (await request('/auth/login', { method: 'POST', urlencoded: { username, password } })).access_token,
  stats: () => request('/admin/stats', { admin: true }),
  aiLabels: () => request('/admin/ai-labels', { admin: true }),
  uploadImage(file) {
    const form = new FormData();
    form.append('file', file);
    return request('/admin/uploads', { method: 'POST', form, admin: true });
  },
  adminSites: crud('/admin/sites'),
  adminArtifacts: crud('/admin/artifacts'),
  adminTours: { ...crud('/admin/tours'), list: () => request('/admin/tours', { admin: true }) },
  adminFeedback: {
    list: () => request('/admin/feedback', { admin: true }),
    remove: (id) => request(`/admin/feedback/${id}`, { method: 'DELETE', admin: true }),
  },
  adminRestorations: () => request('/admin/restorations', { admin: true }),
};
