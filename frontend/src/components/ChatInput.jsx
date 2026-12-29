import { useEffect, useRef, useState } from 'react'
import { ArrowUp, Square } from 'lucide-react'

export default function ChatInput({ busy, onSend, onStop }) {
  const [text, setText] = useState('')
  const box = useRef(null)

  // Grow with the text, up to a limit.
  useEffect(() => {
    box.current.style.height = 'auto'
    box.current.style.height = `${Math.min(box.current.scrollHeight, 180)}px`
  }, [text])

  const submit = () => {
    if (busy || !text.trim()) return
    onSend(text)
    setText('')
  }

  return (
    <div className="glass flex items-end gap-2 rounded-2xl p-2 transition-colors focus-within:border-violet-400/60">
      <textarea
        ref={box}
        rows={1}
        autoFocus
        maxLength={2000}
        value={text}
        aria-label="Your question"
        placeholder="Ask about security, or any topic"
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault()
            submit()
          }
        }}
        className="min-w-0 flex-1 resize-none bg-transparent px-3 py-2.5 text-[15px] text-white outline-none placeholder:text-slate-400"
      />
      {busy ? (
        <button
          onClick={onStop}
          aria-label="Stop generating"
          className="grid size-11 shrink-0 place-items-center rounded-xl border border-white/20 bg-white/10 hover:bg-white/20"
        >
          <Square size={16} fill="currentColor" />
        </button>
      ) : (
        <button
          onClick={submit}
          disabled={!text.trim()}
          aria-label="Send question"
          className="btn-glow grid size-11 shrink-0 place-items-center rounded-xl"
        >
          <ArrowUp size={20} />
        </button>
      )}
    </div>
  )
}
