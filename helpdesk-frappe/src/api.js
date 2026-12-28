
const demoTickets = [
  {
    id: 101,
    title: 'Unable to login to the portal',
    description: 'Student cannot login using college credentials.',
    category: 'software',
    status: 'Open',
    requester_email: 'rahul@gmail.com',
    created_at: '2026-12-25T10:30:00',
  },
  {
    id: 102,
    title: 'Dashboard is not loading',
    description: 'Dashboard shows a blank screen after login.',
    category: 'hardware',
    status: 'In Progress',
    requester_email: 'priya@gmail.com',
    created_at: '2026-12-24T14:20:00',
  },
  {
    id: 103,
    title: 'Request for password reset',
    description: 'Student requested a password reset.',
    category: 'network',
    status: 'Resolved',
    requester_email: 'amit@gmail.com',
    created_at: '2026-12-23T09:15:00',
  },
  {
    id: 104,
    title: 'Payment failed during checkout',
    description: 'Payment failed while paying college fees.',
    category: 'account',
    status: 'Open',
    requester_email: 'neha@gmail.com',
    created_at: '2026-12-26T11:45:00',
  },
  {
    id: 105,
    title: 'Application showing internal server error',
    description: 'Application returns an internal server error.',
    category: 'other',
    status: 'In Progress',
    requester_email: 'jay@gmail.com',
    created_at: '2026-12-26T12:00:00',
  },
  {
    id: 106,
    title: 'Need access to admin panel',
    description: 'Request for admin panel access.',
    category: 'software',
    status: 'Open',
    requester_email: 'test@gmail.com',
    created_at: '2026-12-26T13:10:00',
  },
]

const demoMeta = {
  statuses: ['Open', 'In Progress', 'Resolved'],
  categories: [
    { key: 'software', label: 'Software' },
    { key: 'hardware', label: 'Hardware' },
    { key: 'network', label: 'Network' },
    { key: 'account', label: 'Account' },
    { key: 'other', label: 'Other' },
  ],
}

// Demo ticket history
const demoHistory = {
  101: [
    {
      id: 1,
      action: 'Ticket Created',
      status: 'Open',
      comment: 'Ticket submitted successfully',
      created_at: '2026-12-25T10:30:00',
      user: 'rahul@gmail.com',
    },
    {
      id: 2,
      action: 'Assigned',
      status: 'Open',
      comment: 'Assigned to support team',
      created_at: '2026-12-25T11:00:00',
      user: 'admin@college.com',
    },
  ],

  102: [
    {
      id: 1,
      action: 'Ticket Created',
      status: 'Open',
      comment: 'Ticket submitted successfully',
      created_at: '2026-12-24T14:20:00',
      user: 'priya@gmail.com',
    },
    {
      id: 2,
      action: 'Status Changed',
      status: 'In Progress',
      comment: 'Technical team is investigating',
      created_at: '2026-12-24T15:00:00',
      user: 'support@college.com',
    },
  ],

  103: [
    {
      id: 1,
      action: 'Ticket Created',
      status: 'Open',
      comment: 'Password reset requested',
      created_at: '2026-12-23T09:15:00',
      user: 'amit@gmail.com',
    },
    {
      id: 2,
      action: 'Resolved',
      status: 'Resolved',
      comment: 'Password reset completed',
      created_at: '2026-12-23T10:00:00',
      user: 'support@college.com',
    },
  ],
}

// Simulated API delay
const delay = (ms = 300) =>
  new Promise((resolve) => setTimeout(resolve, ms))

export const api = {
  meta: async () => {
    await delay()
    return demoMeta
  },

  health: async () => {
    await delay()
    return {
      status: 'ok',
      frappe: 'Demo API',
    }
  },

  listTickets: async (status, category) => {
    await delay(500)

    let result = [...demoTickets]

    if (status) {
      result = result.filter((t) => t.status === status)
    }

    if (category) {
      result = result.filter((t) => t.category === category)
    }

    return result
  },

  getTicket: async (id) => {
    await delay()

    const ticket = demoTickets.find(
      (t) => t.id === Number(id)
    )

    if (!ticket) {
      throw new Error(`Ticket #${id} not found`)
    }

    return ticket
  },

  getHistory: async (id) => {
    await delay()

    const ticket = demoTickets.find(
      (t) => t.id === Number(id)
    )

    if (!ticket) {
      throw new Error(`Ticket #${id} not found`)
    }

    return demoHistory[id] || [
      {
        id: 1,
        action: 'Ticket Created',
        status: ticket.status,
        comment: 'Ticket submitted successfully',
        created_at: ticket.created_at,
        user: ticket.requester_email,
      },
    ]
  },

  createTicket: async (payload) => {
    await delay()

    const ticket = {
      id: Math.max(...demoTickets.map((t) => t.id)) + 1,
      ...payload,
      status: 'Open',
      created_at: new Date().toISOString(),
    }

    demoTickets.unshift(ticket)

    return ticket
  },

  transition: async (id, action, resolutionNote) => {
    await delay()

    const ticket = demoTickets.find(
      (t) => t.id === Number(id)
    )

    if (!ticket) {
      throw new Error(`Ticket #${id} not found`)
    }

    const statusMap = {
      start: 'In Progress',
      resolve: 'Resolved',
      reopen: 'Open',
    }

    const newStatus = statusMap[action]

    if (!newStatus) {
      throw new Error(`Invalid transition: ${action}`)
    }

    ticket.status = newStatus

    const history = demoHistory[id] || []

    history.push({
      id: history.length + 1,
      action: 'Status Changed',
      status: newStatus,
      comment: resolutionNote || `Ticket moved to ${newStatus}`,
      created_at: new Date().toISOString(),
      user: 'admin@college.com',
    })

    demoHistory[id] = history

    return ticket
  },
}
