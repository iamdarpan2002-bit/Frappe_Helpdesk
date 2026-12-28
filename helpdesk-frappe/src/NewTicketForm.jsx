import React, { useState } from 'react'
import { api } from './api.js'

export default function NewTicketForm({ meta, onDone, onCancel }) {
  const [form, setForm] = useState({
    title: '',
    description: '',
    category: 'software',
    requester_email: '',
  })
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setError(null)
    setSaving(true)
    try {
      await api.createTicket(form)
      onDone()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="card">
      <h2>Report an Issue</h2>
      {error && <div className="alert error">{error}</div>}
      <form onSubmit={submit} className="form">
        <label>
          Title *
          <input
            required
            minLength={3}
            maxLength={140}
            value={form.title}
            onChange={set('title')}
            placeholder="e.g. Moodle quiz won't submit"
          />
        </label>

        <label>
          Description *
          <textarea
            required
            minLength={10}
            rows={6}
            value={form.description}
            onChange={set('description')}
            placeholder="What happened? What did you expect? Steps to reproduce…"
          />
        </label>

        <label>
          Category *
          <select value={form.category} onChange={set('category')}>
            {(meta?.categories || [
              { key: 'software', label: 'Software' },
              { key: 'hardware', label: 'Hardware' },
              { key: 'network', label: 'Network' },
              { key: 'account', label: 'Account' },
              { key: 'other', label: 'Other' },
            ]).map((c) => (
              <option key={c.key} value={c.key}>{c.label}</option>
            ))}
          </select>
        </label>

        <label>
          Your email *
          <input
            required
            type="email"
            value={form.requester_email}
            onChange={set('requester_email')}
            placeholder="you@campus.edu"
          />
        </label>

        <div className="form-actions">
          <button type="submit" className="btn primary" disabled={saving}>
            {saving ? 'Submitting…' : 'Submit Ticket'}
          </button>
          <button type="button" className="btn" onClick={onCancel}>
            Cancel
          </button>
        </div>
      </form>
    </section>
  )
}
