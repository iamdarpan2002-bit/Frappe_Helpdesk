import TicketList from './TicketList.jsx'
import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'
// import NewTicketForm from './NewTicketForm.jsx'
import TicketDetail from './TicketDetail.jsx'

function App() {
  const ticketId = new URLSearchParams(window.location.search).get('ticketId')

  // const meta = {
  //   statuses: ['Open', 'In Progress', 'Resolved'],
  //   categories: [
  //     { key: 'access_issue', label: 'Access Issue' },
  //     { key: 'technical_issue', label: 'Technical Issue' },
  //     { key: 'billing', label: 'Billing' },
  //   ],
  // }

  const [view, setView] = useState('list') // 'list' | 'new' | 'detail'
  const [selectedId, setSelectedId] = useState(null)
  const [meta, setMeta] = useState(null)
  const [health, setHealth] = useState(null)

  useEffect(() => {
    api.meta().then(setMeta).catch(() => {})
    api.health().then(setHealth).catch(() => setHealth({ status: 'error' }))
  }, [])

  const openTicket = useCallback((id) => {
    setSelectedId(id)
    setView('detail')
  }, [])

  const backToList = useCallback(() => {
    setView('list')
    setSelectedId(null)
  }, [])


  const handleOpen = (id) => {
    alert(`Opening ticket #${id}`)
  }

  return (
     <div className="app">
      <header className="app-header">
        <h1>Campus Helpdesk</h1>
        <div className="header-right">
          {health && (
            <span className={`health ${health.status}`} title={health.frappe || ''}>
              {health.status === 'ok' ? '● Backend online' : '○ Backend offline'}
            </span>
          )}
          {view !== 'new' && (
            <button className="btn primary" onClick={() => setView('new')}>
              + Report Issue
            </button>
          )}
        </div>
      </header>

      <main>
        {view === 'list' && (
          <TicketList meta={meta} onOpen={openTicket} />
        )}
        {view === 'new' && (
          <h1>New Ticket Form Placeholder</h1>
          // <NewTicketForm
          //   meta={meta}
          //   onDone={() => setView('list')}
          //   onCancel={() => setView('list')}
          // />
        )}
        {view === 'detail' && selectedId && (
          <TicketDetail
            ticketId={selectedId}
            meta={meta}
            onBack={backToList}
          />
        )}
      </main>
    </div>

  )
}

export default App
