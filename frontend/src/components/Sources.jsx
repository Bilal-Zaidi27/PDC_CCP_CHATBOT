import { AnimatePresence, motion } from 'framer-motion'
import { BookOpen, ChevronDown, FileText } from 'lucide-react'

/** Expandable cards for the passages an answer was built from. */
export default function Sources({ sources, open, onToggle }) {
  return (
    <div className="mt-4 border-t border-white/10 pt-3">
      <p className="mb-2 flex items-center gap-2 text-xs font-medium text-slate-300">
        <BookOpen size={14} className="text-violet-300" />
        Retrieved sources ({sources.length})
      </p>
      <div className="space-y-2">
        {sources.map((source) => {
          const expanded = open.has(source.number)
          return (
            <div
              key={source.number}
              className={`overflow-hidden rounded-xl border transition-colors ${
                expanded ? 'border-violet-400/40 bg-violet-500/10' : 'border-white/10 bg-white/4 hover:border-white/25'
              }`}
            >
              <button
                onClick={() => onToggle(source.number)}
                aria-expanded={expanded}
                className="flex w-full items-center gap-2.5 px-3 py-2 text-left text-xs"
              >
                <span
                  className={`grid size-5 shrink-0 place-items-center rounded-md font-semibold ${
                    source.cited ? 'bg-violet-500 text-white' : 'bg-white/10 text-slate-300'
                  }`}
                >
                  {source.number}
                </span>
                <FileText size={14} className="shrink-0 text-blue-300" />
                <span className="min-w-0 flex-1 truncate text-slate-200" title={source.document}>
                  {source.document}
                </span>
                <span className="shrink-0 text-slate-400">Page {source.page}</span>
                <span className="hidden shrink-0 text-slate-400 sm:inline">
                  {Math.round(source.score * 100)}% match
                </span>
                <ChevronDown
                  size={14}
                  className={`shrink-0 text-slate-400 transition-transform ${expanded ? 'rotate-180' : ''}`}
                />
              </button>
              <AnimatePresence initial={false}>
                {expanded && (
                  <motion.div
                    initial={{ height: 0 }}
                    animate={{ height: 'auto' }}
                    exit={{ height: 0 }}
                    transition={{ duration: 0.2 }}
                  >
                    <blockquote className="max-h-60 overflow-y-auto px-3 pb-3 pl-10 text-xs leading-relaxed whitespace-pre-line text-slate-300">
                      {source.snippet}
                    </blockquote>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          )
        })}
      </div>
    </div>
  )
}
