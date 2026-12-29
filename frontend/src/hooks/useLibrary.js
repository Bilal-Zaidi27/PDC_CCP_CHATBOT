import { useCallback, useEffect, useState } from 'react'
import { api } from '../services/api'

/** Documents, dashboard numbers and chat history, kept fresh from the backend. */
export function useLibrary() {
  const [stats, setStats] = useState(null)
  const [documents, setDocuments] = useState([])
  const [conversations, setConversations] = useState([])
  const [offline, setOffline] = useState(false)

  const refresh = useCallback(async () => {
    try {
      const [s, d, c] = await Promise.all([api.stats(), api.documents(), api.conversations()])
      setStats(s)
      setDocuments(d)
      setConversations(c)
      setOffline(false)
    } catch {
      setOffline(true)
    }
  }, [])

  // Poll quickly only while something is changing.
  const active = offline || documents.some((d) => d.status === 'processing')
  useEffect(() => {
    refresh()
    const timer = setInterval(refresh, active ? 1500 : 15000)
    return () => clearInterval(timer)
  }, [refresh, active])

  return { stats, documents, conversations, offline, refresh }
}
