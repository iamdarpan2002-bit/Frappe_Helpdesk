import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'
import { StatusBadge } from './TicketList.jsx'

// Component to display details of a single ticket 
export default function TicketDetail({ ticketId, meta, onBack }) {
  const [ticket, setTicket] = useState(null)
  const [history, setHistory] = useState([])
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)

  // Resolve dialog state
  const [showResolve, setShowResolve] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setError(null)
    try {
      const [t, h] = await Promise.all([
        api.getTicket(ticketId),
        api.getHistory(ticketId),
      ])
      setTicket(t)
      setHistory(h)
    } catch (e) {
      setError(e.message)
    }
  }, [ticketId])

  useEffect(() => {
    load()
  }, [load])

  const runTransition = async (action, resolutionNote) => {
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      await api.transition(ticketId, action, resolutionNote)
      setNotice(
        action === 'start'
          ? 'Ticket moved to In Progress.'
          : 'Ticket resolved. Thank you!'
      )
      setShowResolve(false)
      setNote('')
      await load()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (error && !ticket) {
    return (
      <section>
        <button className="btn" onClick={onBack}>← Back</button>
        <div className="alert error">{error}</div>
      </section>
    )
  }
  if (!ticket) return <p className="muted">Loading…</p>

  const canStart = ticket.status === 'Open'
  const canResolve = ticket.status === 'In Progress'

  return (
    <section>
      <button className="btn" onClick={onBack}>← Back to tickets</button>

      {error && <div className="alert error">{error}</div>}
      {notice && <div className="alert success">{notice}</div>}

      <div className="card">
        <div className="ticket-head">
          <div>
            <h2>#{ticket.id} — {ticket.title}</h2>
            <p className="muted">
              {ticket.category ? ticket.category.replace('_', ' ') : 'Uncategorized'} ·{' '}
              opened by {ticket.requester_email} ·{' '}
              {ticket.created_at ? new Date(ticket.created_at).toLocaleString() : ''}
            </p>
          </div>
          <StatusBadge status={ticket.status} />
        </div>

        <p className="description">{ticket.description}</p>

        {ticket.resolution_note && (
          <div className="resolution">
            <strong>Resolution note:</strong> {ticket.resolution_note}
          </div>
        )}

        <div className="actions">
          {canStart && (
            <button
              className="btn primary"
              disabled={busy}
              onClick={() => runTransition('start')}
            >
              Start Progress
            </button>
          )}
          {canResolve && (
            <button
              className="btn primary"
              disabled={busy}
              onClick={() => setShowResolve(true)}
            >
              Resolve Ticket
            </button>
          )}
          {ticket.status === 'Resolved' && (
            <span className="muted">This ticket is closed.</span>
          )}
        </div>
      </div>

      <div className="card">
        <h3>History</h3>
        {history.length === 0 ? (
          <p className="muted">No history entries.</p>
        ) : (
          <ul className="timeline">
            {history.map((h) => (
              <li key={h.id}>
                <span className="time">{new Date(h.timestamp).toLocaleString()}</span>
                <span className="summary">{h.summary}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {showResolve && (
        <div className="modal-backdrop" onClick={() => setShowResolve(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>Resolve ticket #{ticket.id}</h3>
            <label>
              Resolution note *
              <textarea
                rows={4}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Describe how the issue was resolved…"
              />
            </label>
            <div className="form-actions">
              <button
                className="btn primary"
                disabled={busy || !note.trim()}
                onClick={() => runTransition('resolve', note)}
              >
                {busy ? 'Resolving…' : 'Confirm Resolution'}
              </button>
              <button className="btn" onClick={() => setShowResolve(false)}>
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
