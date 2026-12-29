import { Bot, Database, FileText, Layers, MessageCircleQuestion } from 'lucide-react'

const KNOWLEDGE = {
  ready: ['Ready', 'text-emerald-300', 'Your documents are indexed and searchable.'],
  processing: ['Processing', 'text-blue-300', 'New documents are being indexed.'],
  empty: ['Empty', 'text-amber-300', 'Upload a PDF to start.'],
}

function Stat({ icon: Icon, label, value }) {
  return (
    <div className="glass rounded-2xl p-5">
      <div className="flex items-center justify-between text-sm text-slate-300">
        {label}
        <Icon size={19} className="text-violet-300" />
      </div>
      <p className="mt-4 font-display text-4xl font-semibold text-white">{value ?? '–'}</p>
    </div>
  )
}

export default function DashboardPage({ stats, documents, onKnowledge }) {
  const [state, color, detail] = KNOWLEDGE[stats?.knowledge_base] ?? ['Unknown', 'text-slate-300', 'Waiting for the backend.']
  const largest = Math.max(1, ...documents.map((d) => d.chunks))
  return (
    <div className="mx-auto w-full max-w-5xl space-y-4 overflow-y-auto px-2 py-4 sm:px-4">
      <div className="grid gap-4 sm:grid-cols-3">
        <Stat icon={FileText} label="Uploaded documents" value={stats?.documents} />
        <Stat icon={Layers} label="Processed chunks" value={stats?.chunks} />
        <Stat icon={MessageCircleQuestion} label="Questions asked" value={stats?.questions} />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="glass rounded-2xl p-5">
          <h2 className="flex items-center gap-2 text-sm text-slate-300">
            <Bot size={18} className="text-violet-300" /> Current AI model
          </h2>
          <p className="mt-3 text-xl font-semibold break-words text-white">{stats?.llm.model ?? '–'}</p>
          <p className={`mt-1 text-sm ${stats?.llm.ready ? 'text-emerald-300' : 'text-amber-300'}`}>
            {stats?.llm.detail}
          </p>
          <p className="mt-3 text-sm text-slate-300">Other topics: {stats?.llm.general_model ?? '–'}</p>
          <p className="mt-1 text-sm text-slate-300">Embeddings: {stats?.embedding_model ?? '–'}</p>
        </div>
        <div className="glass rounded-2xl p-5">
          <h2 className="flex items-center gap-2 text-sm text-slate-300">
            <Database size={18} className="text-violet-300" /> Knowledge base status
          </h2>
          <p className={`mt-3 text-xl font-semibold ${color}`}>{state}</p>
          <p className="mt-1 text-sm text-slate-300">{detail}</p>
          <button onClick={onKnowledge} className="mt-3 text-sm text-violet-300 underline underline-offset-4 hover:text-violet-200">
            Manage documents
          </button>
        </div>
      </div>

      <div className="glass rounded-2xl p-5">
        <h2 className="mb-4 text-sm text-slate-300">Chunks per document</h2>
        {documents.length === 0 && <p className="text-sm text-slate-400">No documents yet.</p>}
        <ul className="space-y-4">
          {documents.map((doc) => (
            <li key={doc.id} className="text-sm">
              <div className="mb-1.5 flex justify-between gap-4">
                <span className="truncate text-slate-200" title={doc.name}>{doc.name}</span>
                <span className="shrink-0 text-slate-300">{doc.status === 'ready' ? doc.chunks : doc.status}</span>
              </div>
              <div className="h-2 rounded-full bg-white/8">
                <div
                  className="h-2 rounded-full bg-violet-500"
                  style={{ width: `${(doc.chunks / largest) * 100}%` }}
                />
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
