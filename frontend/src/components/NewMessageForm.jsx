import { useState } from 'react'

export default function NewMessageForm({ API, onSuccess, onCancel }) {
  const [form, setForm] = useState({ channel: 'EMAIL', sender: '', subject: '', body: '' })
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.sender.trim() || !form.body.trim()) return
    setLoading(true)
    try {
      await fetch(`${API}/api/messages`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      setForm({ channel: 'EMAIL', sender: '', subject: '', body: '' })
      onSuccess()
    } catch (e) {
      console.error('Failed to create message', e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="px-4 py-3 bg-gray-900/80 border-b border-blue-800 shrink-0">
      <form onSubmit={handleSubmit} className="flex flex-wrap gap-2 items-end">
        <div className="flex flex-col gap-0.5">
          <label className="text-xs text-gray-500">Kanał</label>
          <select
            value={form.channel}
            onChange={e => setForm(f => ({ ...f, channel: e.target.value }))}
            className="bg-gray-800 border border-gray-600 rounded px-2 py-1 text-xs text-gray-100"
          >
            <option value="EMAIL">Email</option>
            <option value="SMS">SMS</option>
            <option value="VOICEMAIL">Voicemail</option>
          </select>
        </div>
        <div className="flex flex-col gap-0.5">
          <label className="text-xs text-gray-500">Nadawca</label>
          <input
            required
            placeholder="email lub telefon"
            value={form.sender}
            onChange={e => setForm(f => ({ ...f, sender: e.target.value }))}
            className="bg-gray-800 border border-gray-600 rounded px-2 py-1 text-xs text-gray-100 w-44"
          />
        </div>
        <div className="flex flex-col gap-0.5">
          <label className="text-xs text-gray-500">Temat</label>
          <input
            placeholder="(opcjonalnie)"
            value={form.subject}
            onChange={e => setForm(f => ({ ...f, subject: e.target.value }))}
            className="bg-gray-800 border border-gray-600 rounded px-2 py-1 text-xs text-gray-100 w-44"
          />
        </div>
        <div className="flex flex-col gap-0.5 flex-1 min-w-48">
          <label className="text-xs text-gray-500">Treść</label>
          <input
            required
            placeholder="Treść wiadomości..."
            value={form.body}
            onChange={e => setForm(f => ({ ...f, body: e.target.value }))}
            className="bg-gray-800 border border-gray-600 rounded px-2 py-1 text-xs text-gray-100 w-full"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="px-3 py-1 bg-blue-700 hover:bg-blue-600 disabled:opacity-50 rounded text-xs font-semibold transition-colors"
        >
          {loading ? '⏳ Wysyłam...' : 'Wyślij'}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded text-xs transition-colors"
        >
          Anuluj
        </button>
      </form>
    </div>
  )
}
