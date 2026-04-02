import { useState, useEffect, useRef } from 'react'

export function useNotifications(notifications, setNotifications, fetchStats, API) {
  const [showNotifications, setShowNotifications] = useState(false)
  const notifRef = useRef(null)

  useEffect(() => {
    const handler = (e) => {
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setShowNotifications(false)
      }
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [])

  const handleMarkRead = async (id) => {
    await fetch(`${API}/api/notifications/${id}/read`, { method: 'POST' })
    setNotifications(prev => prev.filter(n => n.id !== id))
    fetchStats()
  }

  const handleMarkAllRead = async () => {
    await Promise.all(notifications.map(n =>
      fetch(`${API}/api/notifications/${n.id}/read`, { method: 'POST' })
    ))
    setNotifications([])
    fetchStats()
  }

  return {
    showNotifications, setShowNotifications,
    notifRef,
    handleMarkRead,
    handleMarkAllRead,
  }
}
