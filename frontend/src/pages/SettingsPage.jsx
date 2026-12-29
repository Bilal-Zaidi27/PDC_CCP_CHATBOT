import { useEffect, useState } from 'react'
import { api } from '../services/api'

function Field({ label, hint, id, children }) {
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium text-white">{label}</label>
      <p className="mt-1 mb-3 text-sm text-slate-300">{hint}</p>
      {children}
    </div>
  )
}

export default function SettingsPage({ stats, onChange }) {
  const [form, setForm] = useState(null)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    api.settings().then(setForm, (error) => setNotice(error.message))
  }, [])

  const set = (key, value) => {
    setNotice('')
    setForm((f) => ({ ...f, [key]: value }))
  }
  const save = async (e) => {
    e.preventDefault()
    try {
      const { model, general_model, ...rest } = form
      setForm(await api.saveSettings(local ? form : rest))
      setNotice('Settings saved.')
      onChange()
    } catch (error) {
      setNotice(error.message)
    }
  }

  const local = stats?.llm.provider !== 'openai'

  return (
    <div className="mx-auto w-full max-w-2xl overflow-y-auto px-2 py-4 sm:px-4">
      <form onSubmit={save} className="glass space-y-7 rounded-2xl p-6">
        {form && (
          <>
            {[
              ['model', 'AI model for your documents', 'A small model reads your documents quickly.'],
              ['general_model', 'AI model for other topics', 'A larger model knows more facts but writes more slowly.'],
            ].map(([key, label, hint]) => (
              <Field key={key} id={key} label={label} hint={local ? hint : 'Set by LLM_API_MODEL in backend/.env.'}>
                <select
                  id={key}
                  value={form[key]}
                  disabled={!local}
                  onChange={(e) => set(key, e.target.value)}
                  className="w-full rounded-xl border border-white/15 bg-slate-900/80 px-3 py-2.5 text-sm text-white disabled:opacity-60"
                >
                  {[...new Set([form[key], ...(stats?.llm.models ?? [])])].map((model) => (
                    <option key={model}>{model}</option>
                  ))}
                </select>
              </Field>
            ))}
            <Field
              id="top_k"
              label={`Passages per answer: ${form.top_k}`}
              hint="How many document passages the AI reads. More passages take longer."
            >
              <input id="top_k" type="range" min="1" max="8" value={form.top_k} className="w-full accent-violet-500"
                onChange={(e) => set('top_k', Number(e.target.value))} />
            </Field>
            <Field
              id="min_similarity"
              label={`Minimum match: ${Math.round(form.min_similarity * 100)}%`}
              hint="Passages below this similarity are ignored. Raise it for stricter answers."
            >
              <input id="min_similarity" type="range" min="0" max="0.9" step="0.05" value={form.min_similarity}
                className="w-full accent-violet-500"
                onChange={(e) => set('min_similarity', Number(e.target.value))} />
            </Field>
            <label className="flex items-start gap-4">
              <span className="flex-1">
                <span className="text-sm font-medium text-white">Answer topics outside my documents</span>
                <span className="mt-1 block text-sm text-slate-300">
                  Uses the AI model's general knowledge and labels the answer. Turn this off to answer only from
                  your documents.
                </span>
              </span>
              <input type="checkbox" checked={form.general_answers} className="mt-1 size-5 accent-violet-500"
                onChange={(e) => set('general_answers', e.target.checked)} />
            </label>
          </>
        )}
        <div className="flex items-center gap-4">
          <button disabled={!form} className="btn-glow rounded-xl px-5 py-2.5 text-sm font-medium">Save settings</button>
          <p role="status" className="text-sm text-slate-300">{notice}</p>
        </div>
      </form>
    </div>
  )
}
