import TicketList from './TicketList.jsx'

function App() {
  const ticketId = new URLSearchParams(window.location.search).get('ticketId')

  const meta = {
    statuses: ['Open', 'In Progress', 'Resolved'],
    categories: [
      { key: 'access_issue', label: 'Access Issue' },
      { key: 'technical_issue', label: 'Technical Issue' },
      { key: 'billing', label: 'Billing' },
    ],
  }

  const handleOpen = (id) => {
    alert(`Opening ticket #${id}`)
  }

  return (
    <>
       <TicketList meta={meta} onOpen={handleOpen} />
    </>
  )
}

export default App
