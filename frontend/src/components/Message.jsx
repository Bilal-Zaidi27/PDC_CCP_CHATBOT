import { memo, useState } from 'react'
import { motion } from 'framer-motion'
import { AlertTriangle, Globe, ShieldCheck } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import Sources from './Sources'

function Thinking({ general, found }) {
  return (
    <div className="flex items-center gap-3 py-1 text-sm text-slate-300" role="status">
      <span className="flex gap-1.5">
        {[0, 1, 2].map((i) => (
          <motion.span
            key={i}
            className="size-2 rounded-full bg-violet-400"
            animate={{ opacity: [0.25, 1, 0.25] }}
            transition={{ duration: 1.2, repeat: Infinity, delay: i * 0.2 }}
          />
        ))}
      </span>
      {general
        ? 'Writing an answer'
        : found
          ? `Found ${found} ${found === 1 ? 'passage' : 'passages'}. Reading and writing an answer`
          : 'Searching your documents'}
    </div>
  )
}

function Message({ message }) {
  const [open, setOpen] = useState(() => new Set())
  const toggle = (number) =>
    setOpen((previous) => {
      const next = new Set(previous)
      if (!next.delete(number)) next.add(number)
      return next
    })

  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className="btn-glow max-w-[85%] rounded-2xl rounded-br-md px-4 py-3 text-[15px] leading-relaxed break-words whitespace-pre-wrap">
          {message.content}
        </div>
      </div>
    )
  }

  // Turn "[1]" into a link, which is drawn as a button that opens source 1.
  const text = message.content
    .replace(/\n(?=\[\d+\])/g, '\n\n') // Lines that begin with a citation stay separate.
    .replace(/\[(\d+)\](?!\()/g, '[$1](#source-$1)')
  const link = ({ href, children }) => {
    if (!href?.startsWith('#source-')) return <span>{children}</span>
    const number = Number(href.slice(8))
    return (
      <button
        onClick={() => toggle(number)}
        disabled={!message.sources?.length}
        aria-label={`Show source ${number}`}
        className="mx-0.5 inline-grid size-[1.15rem] place-items-center rounded-md bg-violet-500/40 align-text-top text-[11px] font-semibold text-violet-100 hover:bg-violet-500"
      >
        {children}
      </button>
    )
  }

  return (
    <div className="flex gap-3">
      <span className="btn-glow mt-1 hidden size-9 shrink-0 place-items-center rounded-xl sm:grid">
        <ShieldCheck size={19} />
      </span>
      <div className="glass min-w-0 flex-1 rounded-2xl rounded-tl-md px-4 py-3.5 sm:px-5">
        {message.general && (
          <p className="mb-3 inline-flex items-center gap-2 rounded-lg border border-blue-300/25 bg-blue-400/10 px-2.5 py-1 text-xs text-blue-100">
            <Globe size={13} className="shrink-0" /> General AI knowledge, not from your documents. It may contain mistakes.
          </p>
        )}
        {message.pending && !message.content && <Thinking general={message.general} found={message.sources?.length} />}
        {message.content && (
          <div className="answer text-[15px] leading-relaxed break-words">
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ a: link, img: () => null }}>
              {text}
            </ReactMarkdown>
          </div>
        )}
        {message.error && (
          <p className="flex items-start gap-2 text-sm text-amber-200" role="alert">
            <AlertTriangle size={17} className="mt-0.5 shrink-0" /> {message.error}
          </p>
        )}
        {message.stopped && <p className="mt-2 text-xs text-slate-400">You stopped this answer.</p>}
        {message.sources?.length > 0 && (
          <Sources sources={message.sources} open={open} onToggle={toggle} />
        )}
      </div>
    </div>
  )
}

export default memo(Message)
