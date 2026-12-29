import { useCallback, useRef, useState } from 'react'
import { api } from '../services/api'

/** Holds the open conversation and streams answers into it. */
export function useChat(onSaved) {
  const [messages, setMessages] = useState([])
  const [conversationId, setConversationId] = useState(null)
  const [busy, setBusy] = useState(false)
  const controller = useRef(null)

  const stop = useCallback(() => controller.current?.abort(), [])

  const reset = useCallback(() => {
    controller.current?.abort()
    controller.current = null
    setMessages([])
    setConversationId(null)
    setBusy(false)
  }, [])

  const open = useCallback(
    async (id) => {
      const data = await api.conversation(id)
      reset()
      setConversationId(id)
      setMessages(data.messages)
    },
    [reset],
  )

  const send = useCallback(
    async (text) => {
      const question = text.trim()
      if (!question || controller.current) return
      const current = new AbortController()
      controller.current = current
      setBusy(true)
      setMessages((list) => [
        ...list,
        { role: 'user', content: question },
        { role: 'assistant', content: '', sources: [], pending: true },
      ])

      // Ignore late events after the user has moved to another conversation.
      const active = () => controller.current === current
      const patch = (change) =>
        active() &&
        setMessages((list) => {
          const last = list[list.length - 1]
          return [...list.slice(0, -1), { ...last, ...change(last) }]
        })

      let finished = false
      try {
        await api.chat(
          question,
          conversationId,
          (event) => {
            if (event.type === 'start' && active()) setConversationId(event.conversation_id)
            if (event.type === 'sources') patch(() => ({ sources: event.sources }))
            if (event.type === 'general') patch(() => ({ general: true, sources: [] }))
            if (event.type === 'token') patch((m) => ({ content: m.content + event.text }))
            if (event.type === 'done') {
              finished = true
              patch(() => ({ content: event.answer, sources: event.sources, general: event.general, pending: false }))
            }
            if (event.type === 'error') {
              finished = true
              patch(() => ({ error: event.message, sources: [], pending: false }))
            }
          },
          current.signal,
        )
        if (!finished) patch(() => ({ error: 'The answer was cut off.', pending: false }))
      } catch (error) {
        patch(() =>
          current.signal.aborted
            ? { stopped: true, pending: false }
            : { error: error.message, pending: false },
        )
      } finally {
        if (active()) {
          controller.current = null
          setBusy(false)
        }
        onSaved()
      }
    },
    [conversationId, onSaved],
  )

  return { messages, conversationId, busy, send, stop, reset, open }
}
