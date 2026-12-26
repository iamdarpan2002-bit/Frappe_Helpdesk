import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'

const ALL = ''

export default function TicketList({ meta, onOpen }) {
  const [tickets, setTickets] = useState([])
  const [status, setStatus] = useState(ALL)
  const [category, setCategory] = useState(ALL)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.listTickets(status || null, category || null)
      setTickets(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [status, category])

  useEffect(() => {
    load()
  }, [load])

  return (
    <section>
      <div className="filters">
        <label>
          Status
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value={ALL}>All</option>
            {(meta?.statuses || []).map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Category
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value={ALL}>All</option>
            {(meta?.categories || []).map((c) => (
              <option key={c.key} value={c.key}>{c.label}</option>
            ))}
          </select>
        </label>
        <button className="btn" onClick={load}>Refresh</button>
      </div>

      {error && <div className="alert error">{error}</div>}
      {loading && <p className="muted">Loading tickets…</p>}

      {!loading && !error && tickets.length === 0 && (
        <p className="muted">No tickets match the current filters.</p>
      )}

      <table className="ticket-table">
        <thead>
          <tr>
            <th>Ticket</th>
            <th>Title</th>
            <th>Category</th>
            <th>Status</th>
            <th>Requester</th>
            <th>Created</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((t) => (
            <tr key={t.id} onClick={() => onOpen(t.id)} className="clickable">
              <td>#{t.id}</td>
              <td>{t.title}</td>
              <td>{t.category ? t.category.replace('_', ' ') : '—'}</td>
              <td><StatusBadge status={t.status} /></td>
              <td>{t.requester_email}</td>
              <td>{t.created_at ? new Date(t.created_at).toLocaleString() : '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

export function StatusBadge({ status }) {
  const cls =
    status === 'Resolved'
      ? 'badge resolved'
      : status === 'In Progress'
        ? 'badge progress'
        : 'badge open'
  return <span className={cls}>{status}</span>
}
 