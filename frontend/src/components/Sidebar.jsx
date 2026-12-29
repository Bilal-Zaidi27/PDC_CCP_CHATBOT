import { Database, LayoutDashboard, MessageSquare, Plus, Settings, ShieldCheck, Trash2, X } from 'lucide-react'

function NavItem({ icon: Icon, label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      aria-current={active ? 'page' : undefined}
      className={`flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-sm transition-colors ${
        active
          ? 'border-violet-400/40 bg-violet-500/20 text-white'
          : 'border-transparent text-slate-300 hover:bg-white/8 hover:text-white'
      }`}
    >
      <Icon size={18} className={active ? 'text-violet-300' : 'text-slate-400'} />
      {label}
    </button>
  )
}

export default function Sidebar({
  open, view, conversations, conversationId, stats, offline,
  onClose, onNewChat, onView, onKnowledge, onOpenChat, onDeleteChat,
}) {
  const ready = !offline && stats?.llm.ready
  return (
    <>
      {open && <div className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={onClose} />}
      <aside
        className={`glass fixed inset-y-3 left-3 z-40 flex w-68 flex-col rounded-3xl p-4 transition-transform duration-300 lg:static lg:inset-auto lg:visible lg:translate-x-0 ${
          open ? 'translate-x-0' : 'invisible -translate-x-[110%]'
        }`}
      >
        <div className="mb-6 flex items-center gap-3 px-1">
          <span className="btn-glow grid size-10 place-items-center rounded-xl">
            <ShieldCheck size={22} />
          </span>
          <div className="min-w-0 flex-1">
            <p className="font-display font-semibold text-white">SecureMind AI</p>
            <p className="text-xs text-slate-400">Information Security</p>
          </div>
          <button onClick={onClose} aria-label="Close menu" className="p-1 text-slate-400 lg:hidden">
            <X size={20} />
          </button>
        </div>

        <button
          onClick={onNewChat}
          className="btn-glow mb-4 flex items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-medium"
        >
          <Plus size={18} /> New Chat
        </button>

        <nav className="space-y-1">
          <NavItem icon={MessageSquare} label="Chat" active={view === 'chat'} onClick={() => onView('chat')} />
          <NavItem icon={Database} label="Knowledge Base" onClick={onKnowledge} />
          <NavItem icon={LayoutDashboard} label="Dashboard" active={view === 'dashboard'} onClick={() => onView('dashboard')} />
          <NavItem icon={Settings} label="Settings" active={view === 'settings'} onClick={() => onView('settings')} />
        </nav>

        <h2 className="mt-6 mb-2 px-3 text-xs font-medium text-slate-400">Chat History</h2>
        <div className="-mr-2 min-h-0 flex-1 space-y-0.5 overflow-y-auto pr-2">
          {conversations.length === 0 && (
            <p className="px-3 text-sm text-slate-400">Your chats will appear here.</p>
          )}
          {conversations.map((chat) => (
            <div
              key={chat.id}
              className={`group flex items-center rounded-lg transition-colors hover:bg-white/8 ${
                chat.id === conversationId ? 'bg-white/8' : ''
              }`}
            >
              <button
                onClick={() => onOpenChat(chat.id)}
                title={chat.title}
                className="min-w-0 flex-1 truncate px-3 py-2 text-left text-sm text-slate-300"
              >
                {chat.title}
              </button>
              <button
                onClick={() => onDeleteChat(chat.id)}
                aria-label={`Delete chat: ${chat.title}`}
                className="p-2 text-slate-400 hover:text-rose-300 focus-visible:opacity-100 lg:opacity-0 lg:group-hover:opacity-100"
              >
                <Trash2 size={15} />
              </button>
            </div>
          ))}
        </div>

        <div className="glass-inner mt-4 flex items-center gap-3 rounded-xl px-3 py-2.5">
          <span className={`size-2 shrink-0 rounded-full ${ready ? 'bg-emerald-400' : 'bg-amber-400'}`} />
          <div className="min-w-0 text-xs">
            <p className="truncate text-slate-200">{stats?.llm.model ?? 'AI model'}</p>
            <p className="truncate text-slate-400" title={stats?.llm.detail}>
              {offline ? 'Backend offline' : (stats?.llm.detail ?? 'Connecting')}
            </p>
          </div>
        </div>
      </aside>
    </>
  )
}
