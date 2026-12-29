import { useCallback, useState } from 'react'
import { AnimatePresence, MotionConfig } from 'framer-motion'
import { Database, Eraser, Menu } from 'lucide-react'
import KnowledgePanel from './components/KnowledgePanel'
import Sidebar from './components/Sidebar'
import { useChat } from './hooks/useChat'
import { useLibrary } from './hooks/useLibrary'
import ChatPage from './pages/ChatPage'
import DashboardPage from './pages/DashboardPage'
import SettingsPage from './pages/SettingsPage'
import { api } from './services/api'

const TITLES = { chat: 'Information Security Chatbot', dashboard: 'Dashboard', settings: 'Settings' }

export default function App() {
  const library = useLibrary()
  const chat = useChat(library.refresh)
  const [view, setView] = useState('chat')
  const [menu, setMenu] = useState(false)
  const [knowledge, setKnowledge] = useState(false)

  const show = (next) => {
    setView(next)
    setMenu(false)
  }
  const openKnowledge = () => {
    setKnowledge(true)
    setMenu(false)
  }
  const closeKnowledge = useCallback(() => setKnowledge(false), [])
  const newChat = () => {
    chat.reset()
    show('chat')
  }
  const openChat = async (id) => {
    try {
      await chat.open(id)
      show('chat')
    } catch {
      library.refresh()
    }
  }
  const deleteChat = async (id) => {
    if (id === chat.conversationId) chat.reset()
    // A chat that was never saved returns "not found", which needs no message.
    await api.deleteConversation(id).catch(() => {})
    library.refresh()
  }
  const clearChat = () => (chat.conversationId ? deleteChat(chat.conversationId) : chat.reset())

  return (
    <MotionConfig reducedMotion="user">
      <div className="flex h-dvh gap-3 p-3">
        <Sidebar
          open={menu}
          view={view}
          conversations={library.conversations}
          conversationId={chat.conversationId}
          stats={library.stats}
          offline={library.offline}
          onClose={() => setMenu(false)}
          onNewChat={newChat}
          onView={show}
          onKnowledge={openKnowledge}
          onOpenChat={openChat}
          onDeleteChat={deleteChat}
        />
        <main className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center gap-2 px-2 py-2 sm:px-4">
            <button onClick={() => setMenu(true)} aria-label="Open menu" className="glass rounded-xl p-2.5 lg:hidden">
              <Menu size={18} />
            </button>
            <h1 className="min-w-0 flex-1 truncate px-1 font-semibold text-white">{TITLES[view]}</h1>
            {view === 'chat' && chat.messages.length > 0 && (
              <button
                onClick={clearChat}
                title="Clear Chat"
                className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm text-slate-300 transition-colors hover:bg-white/10 hover:text-white"
              >
                <Eraser size={17} /> <span className="hidden sm:inline">Clear Chat</span>
              </button>
            )}
            <button
              onClick={openKnowledge}
              aria-label="Open knowledge base"
              className="glass glass-hover flex items-center gap-2 rounded-xl px-3 py-2 text-sm"
            >
              <Database size={17} className="text-violet-300" />
              <span className="hidden sm:inline">Documents</span>
              <span className="text-slate-300">{library.documents.length}</span>
            </button>
          </header>
          {library.offline && (
            <p role="alert" className="mx-2 rounded-xl border border-amber-300/30 bg-amber-400/10 px-4 py-2 text-sm text-amber-100 sm:mx-4">
              The backend is not reachable. Start it with ./start.sh and this page will reconnect.
            </p>
          )}
          {view === 'chat' && (
            <ChatPage chat={chat} documents={library.documents} onKnowledge={openKnowledge} />
          )}
          {view === 'dashboard' && (
            <DashboardPage stats={library.stats} documents={library.documents} onKnowledge={openKnowledge} />
          )}
          {view === 'settings' && <SettingsPage stats={library.stats} onChange={library.refresh} />}
        </main>
      </div>
      <AnimatePresence>
        {knowledge && (
          <KnowledgePanel documents={library.documents} onChange={library.refresh} onClose={closeKnowledge} />
        )}
      </AnimatePresence>
    </MotionConfig>
  )
}
