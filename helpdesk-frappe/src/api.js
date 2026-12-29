const API_BASE = import.meta.env.VITE_API_BASE || '/api'

async function request(path, options = {}) {
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!resp.ok) {
    let detail = resp.statusText
    try {
      const body = await resp.json()
      detail = body.detail || detail
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail)
  }
  return resp.json()
}

export const api = {
  meta: () => request('/meta'),
  health: () => request('/health'),

  listTickets: (status, category) => {
    const params = new URLSearchParams()
    if (status) params.set('status', status)
    if (category) params.set('category', category)
    const qs = params.toString()
    return request(`/tickets${qs ? `?${qs}` : ''}`)
  },

  getTicket: (id) => request(`/tickets/${id}`),
  getHistory: (id) => request(`/tickets/${id}/history`),

  createTicket: (payload) =>
    request('/tickets', { method: 'POST', body: JSON.stringify(payload) }),

  transition: (id, action, resolutionNote) =>
    request(`/tickets/${id}/transition`, {
      method: 'POST',
      body: JSON.stringify({ action, resolution_note: resolutionNote ?? null }),
    }),
}
