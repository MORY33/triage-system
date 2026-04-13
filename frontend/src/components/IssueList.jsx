import { useState } from 'react'
import { PRIORITY_ORDER, PRIORITY_BADGE_COLOR, CARD_HOVER } from '../constants/priorities'
import { timeAgo, nearestDeadlineDays } from '../utils/dates'

const FILTERS = ['ALL', 'CRITICAL', 'MAINTENANCE', 'FINANCE', 'COMPLAINT', 'ADMIN']

export default function IssueList({ issues, selectedId, onSelect, mobileShowDetail }) {
  const [showResolved, setShowResolved] = useState(false)
  const [filter, setFilter] = useState('ALL')

  const open = issues
    .filter(i => i.status === 'OPEN')
    .filter(i => {
      if (filter === 'ALL') return true
      return i.priority === filter || i.category === filter
    })
    .sort((a, b) => {
      const pa = PRIORITY_ORDER.indexOf(a.priority)
      const pb = PRIORITY_ORDER.indexOf(b.priority)
      if (pa !== pb) return pa - pb
      return new Date(b.created_at) - new Date(a.created_at)
    })

  const resolved = issues.filter(i => i.status === 'RESOLVED')

  return (
    <aside className={`w-full md:w-[35%] flex-col border-r border-gray-700 bg-gray-900 overflow-hidden shrink-0 ${mobileShowDetail ? 'hidden md:flex' : 'flex'}`}>
      {/* Filter tabs */}
      <div className="flex gap-1 p-2 border-b border-gray-700 flex-wrap">
        {FILTERS.map(f => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-2 py-0.5 text-xs rounded border transition-colors ${
              filter === f
                ? 'bg-gray-600 border-gray-500 text-white'
                : 'bg-gray-800 border-gray-700 text-gray-400 hover:bg-gray-700'
            }`}
          >
            {f === 'ALL' ? 'Wszystkie' : f}
          </button>
        ))}
      </div>

      {/* Open issues */}
      <div className="flex-1 overflow-y-auto">
        {open.length === 0 && (
          <div className="p-6 text-gray-500 text-center text-xs">
            Brak otwartych zgłoszeń
          </div>
        )}

        {open.map(issue => (
          <IssueCard
            key={issue.id}
            issue={issue}
            selected={selectedId === issue.id}
            onClick={() => onSelect(issue.id)}
          />
        ))}

        {/* Resolved section */}
        {resolved.length > 0 && (
          <div className="border-t border-gray-700 mt-1">
            <button
              onClick={() => setShowResolved(v => !v)}
              className="w-full px-3 py-2 text-left text-xs text-gray-400 hover:bg-gray-800 flex items-center gap-2 transition-colors"
            >
              <span>{showResolved ? '▼' : '▶'}</span>
              <span>RESOLVED ({resolved.length})</span>
            </button>
            {showResolved &&
              resolved.map(issue => (
                <IssueCard
                  key={issue.id}
                  issue={issue}
                  selected={selectedId === issue.id}
                  onClick={() => onSelect(issue.id)}
                  dimmed
                />
              ))}
          </div>
        )}
      </div>
    </aside>
  )
}

function IssueCard({ issue, selected, onClick, dimmed }) {
  const deadlineDays = nearestDeadlineDays(issue)
  const hasUrgentDeadline = deadlineDays !== null && deadlineDays <= 7

  return (
    <button
      onClick={onClick}
      className={`w-full text-left px-3 py-2.5 border-b border-gray-800 transition-colors ${
        selected
          ? 'bg-gray-700 border-l-2 border-l-blue-400'
          : CARD_HOVER[issue.priority] || 'hover:bg-gray-800'
      } ${dimmed ? 'opacity-50' : ''}`}
    >
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="text-xs text-gray-500 font-mono shrink-0">#{issue.id}</span>
          <span
            className={`text-xs px-1.5 py-0.5 rounded font-bold shrink-0 ${
              PRIORITY_BADGE_COLOR[issue.priority] || 'bg-gray-600 text-white'
            }`}
          >
            {issue.priority}
          </span>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          {hasUrgentDeadline && (
            <span
              className={`text-xs ${deadlineDays <= 0 ? 'text-red-400' : deadlineDays <= 3 ? 'text-orange-400' : 'text-yellow-400'}`}
              title={`Deadline za ${deadlineDays} dni`}
            >
              📅{deadlineDays <= 0 ? '!' : `${deadlineDays}d`}
            </span>
          )}
          <span className="text-xs text-gray-500">{timeAgo(issue.created_at)}</span>
        </div>
      </div>

      <div className="text-sm text-gray-100 leading-snug mb-1.5 line-clamp-2">
        {issue.title}
      </div>

      <div className="flex items-center gap-1.5 text-xs text-gray-400 flex-wrap">
        <span>{issue.sender_type}</span>
        <span className="text-gray-600">·</span>
        <span>{issue.message_count} wiad.</span>
        <span className="text-gray-600">·</span>
        <span>{issue.category}</span>
      </div>

      {issue.message_count >= 2 && !dimmed && (
        <div className="mt-1 text-xs text-blue-400">⚡ agent eskalował</div>
      )}
    </button>
  )
}
