import { useState, useRef } from 'react'
import { timeStr } from '../utils/dates'

export default function KnowledgeBase({ rules, onDelete, onUpdate, onAdd }) {
  const [editingId, setEditingId] = useState(null)
  const [editingText, setEditingText] = useState('')
  const [newText, setNewText] = useState('')
  const [adding, setAdding] = useState(false)
  const textareaRef = useRef(null)

  const handleAdd = async () => {
    const text = newText.trim()
    if (!text) return
    setAdding(true)
    try {
      await onAdd(text)
      setNewText('')
    } finally {
      setAdding(false)
    }
  }

  const handleEdit = (rule) => {
    setEditingId(rule.id)
    setEditingText(rule.rule_text)
  }

  const handleSave = (id) => {
    const text = editingText.trim()
    if (!text) return
    onUpdate(id, text)
    setEditingId(null)
  }

  const handleCancel = () => setEditingId(null)

  return (
    <main className="flex-1 overflow-y-auto bg-gray-950 p-4">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-sm font-bold text-white">Baza wiedzy AI</h2>
            <p className="text-xs text-gray-500 mt-0.5">
              Reguły nauczone z korekt admina — używane przy analizie nowych zgłoszeń
            </p>
          </div>
          <span className="text-xs text-gray-600 font-mono">{rules.length} reguł</span>
        </div>

        {/* Add rule form */}
        <div className="border border-gray-800 rounded-md bg-gray-900 p-3 mb-2">
          <div className="text-xs text-gray-500 mb-1.5 font-semibold uppercase tracking-wide">Dodaj regułę ręcznie</div>
          <div className="flex gap-2 items-start">
            <textarea
              ref={textareaRef}
              value={newText}
              onChange={e => setNewText(e.target.value)}
              placeholder="Np. W przypadku awarii windy zawsze nadawaj priorytet CRITICAL..."
              rows={2}
              className="flex-1 bg-gray-800 border border-gray-700 focus:border-blue-600 rounded px-2 py-1.5 text-sm text-gray-100 resize-none focus:outline-none placeholder-gray-600 transition-colors"
              onKeyDown={e => {
                if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleAdd() }
              }}
            />
            <button
              onClick={handleAdd}
              disabled={adding || !newText.trim()}
              className="px-3 py-1.5 text-xs bg-blue-700 hover:bg-blue-600 disabled:opacity-40 disabled:cursor-not-allowed rounded border border-blue-600 transition-colors shrink-0"
            >
              {adding ? '...' : '+ Dodaj'}
            </button>
          </div>
        </div>

        {rules.length === 0 ? (
          <div className="border border-gray-800 rounded-md p-8 text-center text-gray-500 text-xs">
            Brak reguł. Edytuj odpowiedź AI przy rozwiązywaniu zgłoszenia, aby system nauczył się nowej zasady.
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            {rules.map((r, idx) => (
              <div
                key={r.id}
                className="border border-gray-800 rounded-md bg-gray-900 p-3 group"
              >
                <div className="flex items-start gap-3">
                  <span className="text-gray-600 font-mono text-xs shrink-0 mt-0.5 w-6 text-right">
                    {idx + 1}.
                  </span>
                  <div className="flex-1 min-w-0">
                    {editingId === r.id ? (
                      <textarea
                        value={editingText}
                        onChange={e => setEditingText(e.target.value)}
                        rows={3}
                        autoFocus
                        className="w-full bg-gray-800 border border-blue-600 rounded px-2 py-1.5 text-sm text-gray-100 resize-none focus:outline-none leading-relaxed"
                        onKeyDown={e => {
                          if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSave(r.id) }
                          if (e.key === 'Escape') handleCancel()
                        }}
                      />
                    ) : (
                      <p className="text-sm text-gray-200 leading-relaxed">{r.rule_text}</p>
                    )}
                    <div className="flex items-center gap-3 mt-1.5 text-xs text-gray-600">
                      {r.source_issue_id
                        ? <span>🧠 zgłoszenie <span className="font-mono text-gray-500">#{r.source_issue_id}</span></span>
                        : <span>✍️ ręcznie</span>
                      }
                      <span>·</span>
                      <span>{timeStr(r.created_at, { includeYear: true })}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    {editingId === r.id ? (
                      <>
                        <button
                          onClick={() => handleSave(r.id)}
                          className="px-2 py-1 text-xs text-green-400 hover:text-green-300 border border-green-800 hover:border-green-600 rounded transition-colors"
                        >
                          Zapisz
                        </button>
                        <button
                          onClick={handleCancel}
                          className="px-2 py-1 text-xs text-gray-500 hover:text-gray-300 border border-gray-700 rounded transition-colors"
                        >
                          Anuluj
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          onClick={() => handleEdit(r)}
                          className="px-2 py-1 text-xs text-gray-600 hover:text-blue-400 border border-transparent hover:border-gray-700 rounded opacity-0 group-hover:opacity-100 transition-all"
                          title="Edytuj regułę"
                        >
                          Edytuj
                        </button>
                        <button
                          onClick={() => onDelete(r.id)}
                          className="px-2 py-1 text-xs text-gray-600 hover:text-red-400 border border-transparent hover:border-gray-700 rounded opacity-0 group-hover:opacity-100 transition-all"
                          title="Usuń regułę"
                        >
                          Usuń
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </main>
  )
}
