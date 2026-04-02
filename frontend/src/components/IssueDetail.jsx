import { useState, useEffect } from 'react'
import { PRIORITY_BORDER, PRIORITY_TEXT } from '../constants/priorities'
import { timeStr, daysUntil } from '../utils/dates'

const CHANNEL_ICONS = {
  EMAIL: '✉️',
  SMS: '📱',
  VOICEMAIL: '🎙️',
}

function DeadlineBadge({ deadline }) {
  const days = daysUntil(deadline.deadline_date)
  const color =
    days < 0 ? 'bg-red-900/60 border-red-600 text-red-300' :
    days <= 3 ? 'bg-red-900/40 border-red-700 text-red-300' :
    days <= 7 ? 'bg-orange-900/40 border-orange-700 text-orange-300' :
    'bg-yellow-900/30 border-yellow-700 text-yellow-300'

  const label = days < 0 ? `${Math.abs(days)}d temu!` : days === 0 ? 'dziś!' : `za ${days}d`

  return (
    <div className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded border text-xs ${color}`}>
      <span>📅</span>
      <span className="font-semibold">{label}</span>
      <span className="text-gray-400">·</span>
      <span>{deadline.description}</span>
    </div>
  )
}

// Render agent reasoning with step separators highlighted
function AgentReasoning({ text }) {
  if (!text) return null
  const parts = text.split(/(\n--- [^\n]+ ---\n)/g)
  return (
    <div className="text-sm text-gray-200 leading-relaxed whitespace-pre-wrap">
      {parts.map((part, i) => {
        if (/^\n--- [^\n]+ ---\n$/.test(part)) {
          return (
            <div key={i} className="my-1.5 text-xs font-semibold text-blue-400 border-t border-gray-700 pt-1.5">
              {part.trim()}
            </div>
          )
        }
        return <span key={i}>{part}</span>
      })}
    </div>
  )
}

export default function IssueDetail({ detail, onResolve, onPriorityChange, loading, onMobileBack }) {
  const [replies, setReplies] = useState({})
  const [priorityEdit, setPriorityEdit] = useState('')

  useEffect(() => {
    if (detail) {
      const initial = {}
      for (const msg of detail.messages) {
        initial[msg.id] = msg.draft_reply || ''
      }
      setReplies(initial)
      setPriorityEdit(detail.issue.priority)
    }
  }, [detail])

  if (!detail) {
    return (
      <main className="flex-1 hidden md:flex items-center justify-center text-gray-500 text-sm">
        Wybierz zgłoszenie z listy
      </main>
    )
  }

  const { issue, messages, deadlines = [] } = detail
  const isResolved = issue.status === 'RESOLVED'

  const editedReplies = messages.filter(
    msg => (replies[msg.id] || '') !== (msg.draft_reply || '')
  )
  const hasEdits = editedReplies.length > 0

  const handleApproveClean = () => {
    onResolve(issue.id, {
      final_action: issue.suggested_action,
      edited_replies: [],
    })
  }

  const handleApproveEdited = () => {
    onResolve(issue.id, {
      final_action: issue.suggested_action,
      edited_replies: editedReplies.map(msg => ({
        message_id: msg.id,
        final_reply: replies[msg.id],
      })),
    })
  }

  const handlePriorityChange = (e) => {
    const newPriority = e.target.value
    setPriorityEdit(newPriority)
    onPriorityChange(issue.id, newPriority)
  }

  return (
    <main className="flex-1 overflow-y-auto bg-gray-950 p-4 flex flex-col gap-4">
      {/* Mobile back button */}
      <button
        onClick={onMobileBack}
        className="md:hidden flex items-center gap-1 text-xs text-gray-400 hover:text-gray-200 -mt-1 mb-1"
      >
        ← Wróć do listy
      </button>
      {/* Section 1 — Header */}
      <section className={`border rounded-md p-3 ${PRIORITY_BORDER[priorityEdit] || 'border-gray-700'}`}>
        <div className="flex items-center gap-2 mb-2">
          <span className="text-xs text-gray-500 font-mono">#{issue.id}</span>
          <h2 className="text-base font-bold text-white">{issue.title}</h2>
        </div>
        <div className="flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-gray-300">
          <span className="flex items-center gap-1">
            Priorytet:
            <select
              value={priorityEdit}
              onChange={handlePriorityChange}
              disabled={isResolved}
              className={`ml-1 bg-transparent border border-gray-600 rounded px-1 py-0.5 text-xs ${PRIORITY_TEXT[priorityEdit]} disabled:opacity-60`}
            >
              {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(p => (
                <option key={p} value={p} className="bg-gray-900 text-white">{p}</option>
              ))}
            </select>
          </span>
          <span>Kategoria: <strong className="text-white">{issue.category}</strong></span>
          <span>Nadawca: <strong className="text-white">{issue.sender_type}</strong></span>
          <span>Wiadomości: <strong className="text-white">{issue.message_count}</strong></span>
          {isResolved && <span className="text-green-400 font-semibold">RESOLVED</span>}
        </div>

        {/* Deadline badges */}
        {deadlines.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {deadlines.map(d => <DeadlineBadge key={d.id} deadline={d} />)}
          </div>
        )}
      </section>

      {/* Section 2 — Message thread with per-message replies */}
      <section>
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
          Wątek wiadomości
        </h3>
        <div className="flex flex-col gap-3">
          {messages.map((msg) => {
            const replyVal = replies[msg.id] || ''
            const originalDraft = msg.draft_reply || ''
            const wasEdited = replyVal !== originalDraft
            return (
              <div key={msg.id} className="border border-gray-700 rounded-md bg-gray-900">
                <div className="p-2.5">
                  <div className="flex items-center gap-2 text-xs text-gray-400 mb-1.5">
                    <span>{CHANNEL_ICONS[msg.channel] || '💬'} {msg.channel}</span>
                    <span className="text-gray-600">·</span>
                    <span className="font-medium text-gray-300">{msg.sender}</span>
                    <span className="text-gray-600">·</span>
                    <span>{timeStr(msg.created_at)}</span>
                  </div>
                  {msg.subject && (
                    <div className="text-xs text-gray-500 mb-1">Temat: {msg.subject}</div>
                  )}
                  <div className="text-sm text-gray-100 leading-relaxed">{msg.body}</div>
                  {msg.confidence !== null && msg.confidence !== undefined && msg.confidence < 0.8 && (
                    <div className="mt-1.5 text-xs text-yellow-400">
                      ⚠️ Niska pewność transkrypcji ({Math.round(msg.confidence * 100)}%)
                    </div>
                  )}
                </div>
                {originalDraft && (
                  <div className="border-t border-gray-700 p-2.5 bg-gray-900/50">
                    <div className="text-xs text-gray-500 mb-1 font-semibold">
                      Odpowiedź ({msg.channel})
                    </div>
                    <textarea
                      value={replyVal}
                      onChange={e => setReplies(prev => ({ ...prev, [msg.id]: e.target.value }))}
                      disabled={isResolved}
                      rows={msg.channel === 'SMS' ? 2 : 4}
                      className="w-full bg-gray-950 border border-gray-700 rounded p-2 text-sm text-gray-100 resize-y focus:outline-none focus:border-blue-500 disabled:opacity-60 transition-colors"
                    />
                    {wasEdited && !isResolved && (
                      <div className="text-xs text-blue-400 mt-1">
                        Treść zmodyfikowana — zostanie zapisana jako korekta AI
                      </div>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </section>

      {/* Section 3 — AI Analysis */}
      <section>
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
          Analiza AI
        </h3>
        <div className="border border-gray-700 rounded-md p-3 bg-gray-900 flex flex-col gap-2.5">
          {/* <div>
            <div className="text-xs text-gray-500 mb-1 font-semibold uppercase tracking-wide">
              Chain of Thought
            </div>
            <AgentReasoning text={issue.ai_reasoning} />
          </div> */}
          <div className="border-t border-gray-800 pt-2.5">
            <div className="text-xs text-gray-500 mb-1 font-semibold uppercase tracking-wide">
              Sugerowana akcja
            </div>
            <div className="text-sm text-gray-200 leading-relaxed">{issue.suggested_action}</div>
          </div>
        </div>
      </section>

      {/* Section 4 — Actions */}
      <section>
        <div className="flex gap-3 flex-wrap">
          <button
            onClick={handleApproveClean}
            disabled={loading || isResolved || hasEdits}
            className="px-4 py-2 bg-green-700 hover:bg-green-600 disabled:opacity-40 disabled:cursor-not-allowed rounded text-sm font-semibold transition-colors"
          >
            Zatwierdź i wyślij
          </button>
          <button
            onClick={handleApproveEdited}
            disabled={loading || isResolved || !hasEdits}
            className="px-4 py-2 bg-blue-700 hover:bg-blue-600 disabled:opacity-40 disabled:cursor-not-allowed rounded text-sm font-semibold transition-colors"
          >
            Edytuj i zatwierdź
          </button>
          {isResolved && (
            <span className="flex items-center text-xs text-green-400 px-2">
              Zgłoszenie rozwiązane
            </span>
          )}
        </div>
      </section>
    </main>
  )
}
