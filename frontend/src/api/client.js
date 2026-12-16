/**
 * Single place that talks to the backend.  All pages import `api` from here.
 * Base URLs come from Vite env vars (see .env.example); by default everything is same-origin.
 */
const BASE = import.meta.env.VITE_API_BASE || '/api/v1';
const MEDIA = import.meta.env.VITE_MEDIA_BASE || '';

export const media = (u) => (u ? (/^https?:/.test(u) ? u : MEDIA + u) : null);

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

function formatDetail(detail) {
  if (!detail) return null;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((d) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ');
  return null;
}

async function request(path, { method = 'GET', json, form, urlencoded } = {}) {
  const headers = {};
  let body;
  if (json !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(json); }
  else if (form) body = form;
  else if (urlencoded) body = new URLSearchParams(urlencoded);

  let res;
  try { res = await fetch(BASE + path, { method, headers, body }); }
  catch { throw new ApiError('Cannot reach the server. Check that the backend is running.', 0); }

  if (!res.ok) {
    let msg = res.status >= 500
      ? 'The backend is unavailable or encountered an error. Check that it is running and try again.'
      : `Request failed (${res.status})`;
    try { msg = formatDetail((await res.json()).detail) || msg; } catch { /* body was not JSON */ }
    throw new ApiError(msg, res.status);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  // ---- public
  sites: (q) => request(`/sites${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  site: (id) => request(`/sites/${id}`),
  artifacts: () => request('/artifacts'),
  tours: () => request('/tours'),
  tour: (id) => request(`/tours/${id}`),

  // ---- restoration (AI pipeline runs behind this)
  startRestoration(file, shareToTour) {
    const form = new FormData();
    form.append('file', file);
    form.append('share_to_tour', shareToTour ? 'true' : 'false');
    return request('/restorations', { method: 'POST', form });
  },
  restoration: (id) => request(`/restorations/${id}`),
};
