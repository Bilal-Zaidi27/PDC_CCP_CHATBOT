import { useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { ArrowLeftRight, BrickWall, KeyRound, Network, Route, Triangle } from 'lucide-react'
import ChatInput from '../components/ChatInput'
import Message from '../components/Message'

const SUGGESTIONS = [
  [Triangle, 'What is the CIA Triad?'],
  [KeyRound, 'Explain RSA encryption in simple words.'],
  [ArrowLeftRight, 'What is the difference between AES and DES?'],
  [Route, 'How does a VPN work?'],
  [Network, 'Explain IPSec.'],
  [BrickWall, 'What is a firewall?'],
]

function Welcome({ onSend, documents, onKnowledge }) {
  const ready = documents.filter((d) => d.status === 'ready').length
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="m-auto w-full max-w-3xl py-6"
    >
      <h2 className="max-w-xl text-3xl leading-tight font-semibold text-balance text-white sm:text-[2.6rem]">
        What would you like to learn about security?
      </h2>
      <p className="mt-4 max-w-xl leading-relaxed text-slate-300">
        Welcome to SecureMind AI. Security answers come from your own documents, with the page they
        came from. You can ask about other topics too.{' '}
        <button onClick={onKnowledge} className="text-violet-300 underline underline-offset-4 hover:text-violet-200">
          {ready ? `${ready} ${ready === 1 ? 'document' : 'documents'} ready` : 'Upload a PDF to begin'}
        </button>
      </p>
      <div className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {SUGGESTIONS.map(([Icon, question]) => (
          <button
            key={question}
            onClick={() => onSend(question)}
            className="glass glass-hover flex items-center gap-3 rounded-2xl p-4 text-left text-sm leading-snug text-slate-100 sm:min-h-28 sm:flex-col sm:items-start sm:justify-between"
          >
            <Icon size={20} className="shrink-0 text-violet-300" />
            {question}
          </button>
        ))}
      </div>
    </motion.div>
  )
}

export default function ChatPage({ chat, documents, onKnowledge }) {
  const scroller = useRef(null)
  const follow = useRef(true)

  // Follow the answer as it streams, unless the reader has scrolled up.
  useEffect(() => {
    if (chat.messages.length === 0) scroller.current.scrollTop = 0
    else if (follow.current) scroller.current.scrollTop = scroller.current.scrollHeight
  }, [chat.messages])

  const send = (text) => {
    follow.current = true
    chat.send(text)
  }

  return (
    <>
      <div
        ref={scroller}
        onScroll={(e) => {
          const el = e.currentTarget
          follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80
        }}
        className="flex min-h-0 flex-1 flex-col overflow-y-auto px-2 sm:px-4"
      >
        {chat.messages.length === 0 ? (
          <Welcome onSend={send} documents={documents} onKnowledge={onKnowledge} />
        ) : (
          <div className="mx-auto w-full max-w-3xl space-y-5 py-4">
            {chat.messages.map((message, i) => (
              <Message key={i} message={message} />
            ))}
          </div>
        )}
      </div>
      <div className="px-2 sm:px-4">
        <div className="mx-auto w-full max-w-3xl pt-3">
          <ChatInput busy={chat.busy} onSend={send} onStop={chat.stop} />
          <p className="mt-2 text-center text-xs text-slate-400">
            Enter to send, Shift + Enter for a new line. AI can make mistakes, so check the sources.
          </p>
        </div>
      </div>
    </>
  )
}
