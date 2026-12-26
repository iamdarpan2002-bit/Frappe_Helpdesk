// Demo API 
const demoTickets = [
  {
    id: 101,
    title: 'Unable to login to the portal',
    category: 'access_issue',
    status: 'Open',
    requester_email: 'rahul@gmail.com',
    created_at: '2026-12-25T10:30:00',
  },
  {
    id: 102,
    title: 'Dashboard is not loading',
    category: 'technical_issue',
    status: 'In Progress',
    requester_email: 'priya@gmail.com',
    created_at: '2026-12-24T14:20:00',
  },
  {
    id: 103,
    title: 'Request for password reset',
    category: 'access_issue',
    status: 'Resolved',
    requester_email: 'amit@gmail.com',
    created_at: '2026-12-23T09:15:00',
  },
  {
    id: 104,
    title: 'Payment failed during checkout',
    category: 'billing',
    status: 'Open',
    requester_email: 'neha@gmail.com',
    created_at: '2026-12-26T11:45:00',
  },
  {
    id: 105,
    title: 'Application showing internal server error',
    category: 'technical_issue',
    status: 'In Progress',
    requester_email: 'jay@gmail.com',
    created_at: '2026-12-26T12:00:00',
  },
  {
    id: 106,
    title: 'Need access to admin panel',
    category: 'access_issue',
    status: 'Open',
    requester_email: 'test@gmail.com',
    created_at: '2026-12-26T13:10:00',
  },
]

// Simulate API call
export const api = {
  listTickets: async (status = null, category = null) => {
    // Simulate network delay
    await new Promise((resolve) => setTimeout(resolve, 500))

    let result = [...demoTickets]

    if (status) {
      result = result.filter((ticket) => ticket.status === status)
    }

    if (category) {
      result = result.filter((ticket) => ticket.category === category)
    }

    return result
  },
}
