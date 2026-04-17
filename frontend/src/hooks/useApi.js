import { useState, useEffect, useCallback } from 'react'

const API = import.meta.env.VITE_API_URL || ''

export function useApi() {
  const [issues, setIssues] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [stats, setStats] = useState({ processed: 0, rules: 0, unread_notifications: 0, llm: { total_cost_usd: 0, avg_latency_ms: 0, total_calls: 0, triage: { total_cost_usd: 0, messages_triaged: 0, avg_cost_per_message_usd: 0, avg_latency_per_message_ms: 0 } } })
  const [notifications, setNotifications] = useState([])
  const [rules, setRules] = useState([])
  const [deadlines, setDeadlines] = useState([])

  const fetchIssues = useCallback(async () => {
    try {
      const res = await fetch(`${API}/api/issues`)
      setIssues(await res.json())
    } catch (e) {
      console.error('Failed to fetch issues', e)
    }
  }, [])

  const fetchStats = useCallback(async () => {
    try {
      const res = await fetch(`${API}/api/stats`)
      setStats(await res.json())
    } catch (e) {}
  }, [])

  const fetchNotifications = useCallback(async () => {
    try {
      const res = await fetch(`${API}/api/notifications`)
      setNotifications(await res.json())
    } catch (e) {}
  }, [])

  const fetchRules = useCallback(async () => {
    try {
      const res = await fetch(`${API}/api/rules`)
      setRules(await res.json())
    } catch (e) {}
  }, [])

  const fetchDeadlines = useCallback(async () => {
    try {
      const res = await fetch(`${API}/api/deadlines?all=true`)
      setDeadlines(await res.json())
    } catch (e) { console.error('Failed to fetch deadlines', e) }
  }, [])

  useEffect(() => {
    fetchIssues()
    fetchStats()
    fetchNotifications()
    fetchRules()
    fetchDeadlines()
    const interval = setInterval(() => {
      fetchIssues()
      fetchStats()
      fetchNotifications()
      fetchDeadlines()
    }, 10000)
    return () => clearInterval(interval)
  }, [fetchIssues, fetchStats, fetchNotifications, fetchDeadlines])

  useEffect(() => {
    if (!selectedId) { setDetail(null); return }
    fetch(`${API}/api/issues/${selectedId}`)
      .then(r => r.json())
      .then(setDetail)
      .catch(console.error)
  }, [selectedId])

  return {
    issues, setIssues,
    selectedId, setSelectedId,
    detail, setDetail,
    stats,
    notifications, setNotifications,
    rules, setRules,
    deadlines,
    fetchIssues, fetchStats, fetchNotifications, fetchRules, fetchDeadlines,
    API,
  }
}
