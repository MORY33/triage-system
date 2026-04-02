export function timeAgo(dateStr) {
  const diff = (Date.now() - new Date(dateStr + 'Z').getTime()) / 1000
  if (diff < 60) return 'przed chwilą'
  if (diff < 3600) return `${Math.floor(diff / 60)}min temu`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h temu`
  return `${Math.floor(diff / 86400)}d temu`
}

export function nearestDeadlineDays(issue) {
  if (!issue.nearest_deadline_date) return null
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const d = new Date(issue.nearest_deadline_date)
  d.setHours(0, 0, 0, 0)
  return Math.round((d - today) / 86400000)
}

export function daysUntil(dateStr) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const d = new Date(dateStr)
  d.setHours(0, 0, 0, 0)
  return Math.round((d - today) / 86400000)
}

export function timeStr(dateStr, { includeYear = false } = {}) {
  const opts = { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }
  if (includeYear) opts.year = '2-digit'
  return new Date(dateStr + 'Z').toLocaleString('pl-PL', opts)
}
