import { useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import { AlertCircle, CheckCircle2, FileText, LoaderCircle, Trash2, UploadCloud, X } from 'lucide-react'
import { api } from '../services/api'

const size = (bytes) =>
  bytes < 1048576 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1048576).toFixed(1)} MB`

function Status({ doc }) {
  if (doc.status === 'processing')
    return (
      <span className="flex items-center gap-1.5 text-blue-300">
        <LoaderCircle size={13} className="animate-spin" /> Processing
      </span>
    )
  if (doc.status === 'failed')
    return (
      <span className="flex items-start gap-1.5 text-rose-300">
        <AlertCircle size={13} className="mt-0.5 shrink-0" /> {doc.error}
      </span>
    )
  return (
    <span className="flex items-center gap-1.5 text-emerald-300">
      <CheckCircle2 size={13} /> Ready, {doc.pages} pages, {doc.chunks} chunks
    </span>
  )
}

export default function KnowledgePanel({ documents, onChange, onClose }) {
  const input = useRef(null)
  const [uploading, setUploading] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [notices, setNotices] = useState([])
  const [confirming, setConfirming] = useState(null)

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const upload = async (files) => {
    if (!files.length || uploading) return
    setUploading(true)
    setNotices([])
    try {
      const results = await api.upload(files)
      setNotices(results.filter((r) => r.result !== 'accepted').map((r) => `${r.name}: ${r.detail}`))
    } catch (error) {
      setNotices([error.message])
    }
    setUploading(false)
    onChange()
  }

  const remove = async (id) => {
    setConfirming(null)
    try {
      await api.deleteDocument(id)
      setNotices([])
    } catch (error) {
      setNotices([error.message])
    }
    onChange()
  }

  return (
    <>
      <motion.div
        className="fixed inset-0 z-40 bg-black/50"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={onClose}
      />
      <motion.section
        role="dialog"
        aria-modal="true"
        aria-label="Knowledge Base"
        className="glass fixed inset-y-3 right-3 z-50 flex w-[min(26rem,calc(100vw-1.5rem))] flex-col rounded-3xl p-5"
        initial={{ x: '110%' }}
        animate={{ x: 0 }}
        exit={{ x: '110%' }}
        transition={{ type: 'tween', duration: 0.25 }}
      >
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h2 className="text-lg font-semibold text-white">Knowledge Base</h2>
            <p className="text-sm text-slate-300">The chatbot checks these documents first.</p>
          </div>
          <button autoFocus onClick={onClose} aria-label="Close knowledge base" className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10">
            <X size={20} />
          </button>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            upload([...e.dataTransfer.files])
          }}
          className={`rounded-2xl border border-dashed p-5 text-center transition-colors ${
            dragging ? 'border-violet-300 bg-violet-500/20' : 'border-white/25 bg-white/4'
          }`}
        >
          <UploadCloud className="mx-auto mb-2 text-violet-300" size={28} />
          <p className="mb-3 text-sm text-slate-300">Drop PDF files here, up to 25 MB each</p>
          <input
            ref={input}
            type="file"
            accept="application/pdf,.pdf"
            multiple
            hidden
            onChange={(e) => {
              upload([...e.target.files])
              e.target.value = ''
            }}
          />
          <button
            onClick={() => input.current.click()}
            disabled={uploading}
            className="btn-glow rounded-xl px-5 py-2 text-sm font-medium"
          >
            {uploading ? 'Uploading' : 'Upload PDF'}
          </button>
        </div>

        {notices.length > 0 && (
          <ul className="mt-3 space-y-1 rounded-xl border border-amber-300/30 bg-amber-400/10 p-3 text-xs text-amber-100" role="alert">
            {notices.map((notice) => (
              <li key={notice} className="break-words">{notice}</li>
            ))}
          </ul>
        )}

        <h3 className="mt-5 mb-2 text-sm font-medium text-slate-200">Documents ({documents.length})</h3>
        <ul className="-mr-2 min-h-0 flex-1 space-y-2 overflow-y-auto pr-2">
          {documents.length === 0 && (
            <li className="py-6 text-center text-sm text-slate-400">Upload a PDF to start asking questions.</li>
          )}
          {documents.map((doc) => (
            <li key={doc.id} className="glass-inner rounded-xl p-3">
              <div className="flex items-start gap-3">
                <FileText size={20} className="mt-0.5 shrink-0 text-blue-300" />
                <div className="min-w-0 flex-1 text-xs">
                  <p className="truncate text-sm text-white" title={doc.name}>{doc.name}</p>
                  <p className="mb-1 text-slate-400">{size(doc.size)}</p>
                  <Status doc={doc} />
                </div>
                <button
                  onClick={() => setConfirming(doc.id)}
                  disabled={doc.status === 'processing'}
                  aria-label={`Delete ${doc.name}`}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-rose-300 disabled:opacity-30"
                >
                  <Trash2 size={16} />
                </button>
              </div>
              {confirming === doc.id && (
                <div className="mt-3 flex items-center justify-end gap-2 border-t border-white/10 pt-3 text-xs">
                  <span className="mr-auto text-slate-300">Delete this document?</span>
                  <button onClick={() => setConfirming(null)} className="rounded-lg px-3 py-1.5 hover:bg-white/10">Keep</button>
                  <button onClick={() => remove(doc.id)} className="rounded-lg bg-rose-600 px-3 py-1.5 text-white hover:bg-rose-500">Delete</button>
                </div>
              )}
            </li>
          ))}
        </ul>
      </motion.section>
    </>
  )
}
