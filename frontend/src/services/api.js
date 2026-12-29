const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const OFFLINE = 'Cannot reach the backend. Make sure it is running on port 8000.'

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${BASE}/api${path}`, options)
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error(OFFLINE)
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(
      typeof body.detail === 'string' ? body.detail : `Request failed (${response.status}).`,
    )
  }
  return response
}

const json = (path, options) => request(path, options).then((r) => r.json())
const send = (method, body) => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export const api = {
  stats: () => json('/stats'),
  documents: () => json('/documents'),
  upload(files) {
    const form = new FormData()
    for (const file of files) form.append('files', file)
    return json('/documents', { method: 'POST', body: form })
  },
  deleteDocument: (id) => request(`/documents/${id}`, { method: 'DELETE' }),
  conversations: () => json('/conversations'),
  conversation: (id) => json(`/conversations/${id}`),
  deleteConversation: (id) => request(`/conversations/${id}`, { method: 'DELETE' }),
  settings: () => json('/settings'),
  saveSettings: (values) => json('/settings', send('PUT', values)),

  /** Ask a question. onEvent receives each JSON line as the backend streams it. */
  async chat(question, conversationId, onEvent, signal) {
    const response = await request('/chat', {
      ...send('POST', { question, conversation_id: conversationId }),
      signal,
    })
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop()
      for (const line of lines) if (line) onEvent(JSON.parse(line))
    }
  },
}
