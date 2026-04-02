import { useState, useMemo } from 'react'

const MONTH_NAMES_PL = [
  'Styczeń', 'Luty', 'Marzec', 'Kwiecień', 'Maj', 'Czerwiec',
  'Lipiec', 'Sierpień', 'Wrzesień', 'Październik', 'Listopad', 'Grudzień',
]
const DAY_NAMES_PL = ['Pon', 'Wt', 'Śr', 'Czw', 'Pt', 'Sob', 'Nie']

import { PRIORITY_DOT, PRIORITY_BADGE_COLOR } from '../constants/priorities'

function firstWeekdayOfMonth(year, month) {
  return (new Date(year, month, 1).getDay() + 6) % 7
}

function daysInMonth(year, month) {
  return new Date(year, month + 1, 0).getDate()
}

function urgencyClasses(deadlineDateStr) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const d = new Date(deadlineDateStr)
  d.setHours(0, 0, 0, 0)
  const days = Math.round((d - today) / 86400000)
  if (days < 0)   return { badge: 'bg-red-900/60 border-red-600 text-red-300',          label: `${Math.abs(days)}d po term.` }
  if (days === 0) return { badge: 'bg-red-900/60 border-red-600 text-red-300',          label: 'dziś!' }
  if (days <= 3)  return { badge: 'bg-red-900/40 border-red-700 text-red-300',          label: `za ${days}d` }
  if (days <= 7)  return { badge: 'bg-orange-900/40 border-orange-700 text-orange-300', label: `za ${days}d` }
  if (days <= 30) return { badge: 'bg-yellow-900/30 border-yellow-700 text-yellow-300', label: `za ${days}d` }
  return                 { badge: 'bg-green-900/30 border-green-700 text-green-300',    label: `za ${days}d` }
}

function DayCell({ cell, deadlines, onSelectIssue }) {
  if (!cell.isCurrentMonth && deadlines.length === 0) {
    return (
      <div className="min-h-[80px] border-b border-r border-gray-800 p-1.5 opacity-20 bg-gray-950">
        <div className="text-xs font-mono text-gray-500">{cell.day}</div>
      </div>
    )
  }
  return (
    <div className={`min-h-[80px] border-b border-r border-gray-800 p-1.5 ${
      cell.isToday ? 'bg-blue-950/30' : 'bg-gray-950'
    } ${!cell.isCurrentMonth ? 'opacity-40' : ''}`}>
      <div className={`text-xs font-mono mb-1 ${cell.isToday ? 'text-blue-400 font-bold' : 'text-gray-500'}`}>
        {cell.day}
      </div>
      <div className="flex flex-col gap-0.5">
        {deadlines.map(d => {
          const { badge } = urgencyClasses(d.deadline_date)
          return (
            <button
              key={d.id}
              onClick={() => onSelectIssue(d.issue_id)}
              className={`w-full text-left px-1.5 py-0.5 rounded border text-xs truncate leading-snug cursor-pointer hover:opacity-80 transition-opacity ${badge}`}
              title={`${d.description} — ${d.issue_title}`}
            >
              <span className={`inline-block w-1.5 h-1.5 rounded-full mr-1 ${PRIORITY_DOT[d.issue_priority] || 'bg-gray-400'}`} />
              {d.description}
            </button>
          )
        })}
      </div>
    </div>
  )
}

function UpcomingList({ deadlines, onSelectIssue }) {
  const sorted = [...deadlines].sort((a, b) => a.deadline_date.localeCompare(b.deadline_date))

  if (sorted.length === 0) {
    return (
      <div className="border border-gray-800 rounded-md p-8 text-center text-gray-500 text-xs">
        Brak aktywnych terminów. Terminy są wyodrębniane automatycznie przez AI przy przetwarzaniu wiadomości.
      </div>
    )
  }

  return (
    <div>
      <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
        Wszystkie aktywne terminy
      </h3>
      <div className="flex flex-col gap-1.5">
        {sorted.map(d => {
          const { badge, label } = urgencyClasses(d.deadline_date)
          const textColor = badge.split(' ').find(c => c.startsWith('text-')) || 'text-gray-300'
          return (
            <button
              key={d.id}
              onClick={() => onSelectIssue(d.issue_id)}
              className="w-full text-left border border-gray-800 rounded-md bg-gray-900 hover:bg-gray-800 px-3 py-2 transition-colors group"
            >
              <div className="flex items-center gap-3 flex-wrap">
                <span className={`shrink-0 px-1.5 py-0.5 rounded border text-xs font-mono ${badge}`}>
                  {d.deadline_date}
                </span>
                <span className={`shrink-0 text-xs ${textColor}`}>{label}</span>
                <span className="flex-1 min-w-0 text-sm text-gray-200 truncate">{d.description}</span>
                <div className="flex items-center gap-1.5 shrink-0">
                  <span className={`text-xs px-1.5 py-0.5 rounded font-bold ${PRIORITY_BADGE_COLOR[d.issue_priority] || 'bg-gray-600 text-white'}`}>
                    {d.issue_priority}
                  </span>
                  <span className="text-xs text-gray-500 font-mono">#{d.issue_id}</span>
                  <span className="text-xs text-gray-400 truncate max-w-[200px]">{d.issue_title}</span>
                  <span className="text-xs text-gray-600 group-hover:text-blue-400 transition-colors">→</span>
                </div>
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}

export default function Calendar({ deadlines, onSelectIssue }) {
  const today = new Date()
  const [viewYear, setViewYear] = useState(() => today.getFullYear())
  const [viewMonth, setViewMonth] = useState(() => today.getMonth())

  const deadlinesByDate = useMemo(() => {
    const map = {}
    deadlines.forEach(d => {
      if (!map[d.deadline_date]) map[d.deadline_date] = []
      map[d.deadline_date].push(d)
    })
    return map
  }, [deadlines])

  const cells = useMemo(() => {
    const firstWeekday = firstWeekdayOfMonth(viewYear, viewMonth)
    const totalDays = daysInMonth(viewYear, viewMonth)
    const todayStr = today.toISOString().slice(0, 10)
    const result = []

    const prevM = viewMonth === 0 ? 11 : viewMonth - 1
    const prevY = viewMonth === 0 ? viewYear - 1 : viewYear
    const prevDays = daysInMonth(prevY, prevM)
    for (let i = 0; i < firstWeekday; i++) {
      const day = prevDays - firstWeekday + 1 + i
      const dateStr = `${prevY}-${String(prevM + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
      result.push({ day, dateStr, isToday: dateStr === todayStr, isCurrentMonth: false })
    }

    for (let day = 1; day <= totalDays; day++) {
      const dateStr = `${viewYear}-${String(viewMonth + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
      result.push({ day, dateStr, isToday: dateStr === todayStr, isCurrentMonth: true })
    }

    const remainder = result.length % 7
    if (remainder !== 0) {
      const nextM = viewMonth === 11 ? 0 : viewMonth + 1
      const nextY = viewMonth === 11 ? viewYear + 1 : viewYear
      for (let i = 1; i <= 7 - remainder; i++) {
        const dateStr = `${nextY}-${String(nextM + 1).padStart(2, '0')}-${String(i).padStart(2, '0')}`
        result.push({ day: i, dateStr, isToday: dateStr === todayStr, isCurrentMonth: false })
      }
    }

    return result
  }, [viewYear, viewMonth])

  function prevMonth() {
    if (viewMonth === 0) { setViewYear(y => y - 1); setViewMonth(11) }
    else setViewMonth(m => m - 1)
  }

  function nextMonth() {
    if (viewMonth === 11) { setViewYear(y => y + 1); setViewMonth(0) }
    else setViewMonth(m => m + 1)
  }

  function goToday() {
    setViewYear(today.getFullYear())
    setViewMonth(today.getMonth())
  }

  return (
    <div className="flex-1 overflow-y-auto bg-gray-950 p-4">
      <div className="max-w-5xl mx-auto flex flex-col gap-4">

        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-white">Kalendarz terminów</h2>
            <p className="text-xs text-gray-500 mt-0.5">Terminy wyodrębnione z zgłoszeń przez AI</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={prevMonth}
              className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 border border-gray-700 rounded"
            >
              ‹
            </button>
            <span className="text-sm font-semibold text-white w-36 text-center">
              {MONTH_NAMES_PL[viewMonth]} {viewYear}
            </span>
            <button
              onClick={nextMonth}
              className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 border border-gray-700 rounded"
            >
              ›
            </button>
            <button
              onClick={goToday}
              className="px-2 py-1 text-xs bg-gray-700 hover:bg-gray-600 border border-gray-600 rounded ml-1"
            >
              Dziś
            </button>
          </div>
        </div>

        {/* Calendar grid */}
        <div className="border border-gray-700 rounded-md overflow-hidden">
          <div className="grid grid-cols-7 border-b border-gray-700">
            {DAY_NAMES_PL.map(d => (
              <div key={d} className="py-1.5 text-center text-xs text-gray-500 font-semibold uppercase tracking-wide">
                {d}
              </div>
            ))}
          </div>
          <div className="grid grid-cols-7">
            {cells.map((cell, i) => (
              <DayCell
                key={i}
                cell={cell}
                deadlines={cell.dateStr ? (deadlinesByDate[cell.dateStr] || []) : []}
                onSelectIssue={onSelectIssue}
              />
            ))}
          </div>
        </div>

        {/* Upcoming list */}
        <UpcomingList deadlines={deadlines} onSelectIssue={onSelectIssue} />

      </div>
    </div>
  )
}
