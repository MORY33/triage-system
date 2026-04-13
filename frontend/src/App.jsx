import { useState } from 'react'
import { useApi } from './hooks/useApi'
import { useVoice } from './hooks/useVoice'
import { useNotifications } from './hooks/useNotifications'
import Header from './components/Header'
import NewMessageForm from './components/NewMessageForm'
import Footer from './components/Footer'
import IssueList from './components/IssueList'
import IssueDetail from './components/IssueDetail'
import KnowledgeBase from './components/KnowledgeBase'
import Calendar from './components/Calendar'

export default function App() {
  const api = useApi()
  const voice = useVoice(api.API, api.fetchIssues, api.fetchStats, api.selectedId, api.setDetail)
  const notifs = useNotifications(api.notifications, api.setNotifications, api.fetchStats, api.API)

  const [activeTab, setActiveTab] = useState('issues')
  const [restarting, setRestarting] = useState(false)
  const [showNewMessage, setShowNewMessage] = useState(false)
  const [mobileShowDetail, setMobileShowDetail] = useState(false)
  const [loading, setLoading] = useState(false)

  const openCount = api.issues.filter(i => i.status === 'OPEN').length
  const criticalCount = api.issues.filter(i => i.priority === 'CRITICAL' && i.status === 'OPEN').length
  const unreadCount = api.stats.unread_notifications || 0

  const handleResolve = async (issueId, payload) => {
    setLoading(true)
    try {
      await fetch(`${api.API}/api/issues/${issueId}/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      await api.fetchIssues()
      await api.fetchStats()
      await api.fetchRules()
      api.setSelectedId(null)
      api.setDetail(null)
      setMobileShowDetail(false)
    } finally {
      setLoading(false)
    }
  }

  const handleReopen = async (issueId) => {
    setLoading(true)
    try {
      await fetch(`${api.API}/api/issues/${issueId}/reopen`, { method: 'POST' })
      await api.fetchIssues()
      await api.fetchStats()
      const res = await fetch(`${api.API}/api/issues/${issueId}`)
      api.setDetail(await res.json())
    } finally {
      setLoading(false)
    }
  }

  const handlePriorityChange = async (issueId, priority) => {
    await fetch(`${api.API}/api/issues/${issueId}/priority`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ priority }),
    })
    await api.fetchIssues()
    if (api.selectedId === issueId) {
      const res = await fetch(`${api.API}/api/issues/${issueId}`)
      api.setDetail(await res.json())
    }
  }

  const handleRestart = async () => {
    setRestarting(true)
    try {
      await fetch(`${api.API}/api/reset`, { method: 'POST' })
      await Promise.all([api.fetchIssues(), api.fetchStats(), api.fetchNotifications(), api.fetchRules()])
      api.setSelectedId(null)
      api.setDetail(null)
      setMobileShowDetail(false)
    } finally {
      setRestarting(false)
    }
  }

  const handleDeleteRule = async (id) => {
    await fetch(`${api.API}/api/rules/${id}`, { method: 'DELETE' })
    api.setRules(prev => prev.filter(r => r.id !== id))
    api.fetchStats()
  }

  const handleSaveRule = async (id, text) => {
    await fetch(`${api.API}/api/rules/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rule_text: text }),
    })
    api.setRules(prev => prev.map(r => r.id === id ? { ...r, rule_text: text } : r))
  }

  const handleAddRule = async (text) => {
    const res = await fetch(`${api.API}/api/rules`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rule_text: text }),
    })
    const newRule = await res.json()
    api.setRules(prev => [newRule, ...prev])
    api.fetchStats()
  }

  const refreshDetail = async (issueId) => {
    const res = await fetch(`${api.API}/api/issues/${issueId}`)
    api.setDetail(await res.json())
  }

  const handleNoteAdd = async (issueId, text) => {
    await fetch(`${api.API}/api/issues/${issueId}/notes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    })
    await refreshDetail(issueId)
  }

  const handleNoteEdit = async (issueId, noteId, text) => {
    await fetch(`${api.API}/api/issues/${issueId}/notes/${noteId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    })
    await refreshDetail(issueId)
  }

  const handleNoteDelete = async (issueId, noteId) => {
    await fetch(`${api.API}/api/issues/${issueId}/notes/${noteId}`, { method: 'DELETE' })
    await refreshDetail(issueId)
  }

  const handleCalendarSelectIssue = (issueId) => {
    setActiveTab('issues')
    api.setSelectedId(issueId)
  }

  const handleNewMessageSuccess = () => {
    setShowNewMessage(false)
    setTimeout(() => { api.fetchIssues(); api.fetchStats() }, 3000)
    setTimeout(() => { api.fetchIssues(); api.fetchStats() }, 8000)
  }

  return (
    <div className="flex flex-col h-screen bg-gray-950 text-gray-100 text-sm" style={{ fontFamily: 'ui-monospace, monospace' }}>
      <Header
        activeTab={activeTab} setActiveTab={setActiveTab}
        openCount={openCount} criticalCount={criticalCount} unreadCount={unreadCount}
        showNewMessage={showNewMessage} setShowNewMessage={setShowNewMessage}
        showNotifications={notifs.showNotifications} setShowNotifications={notifs.setShowNotifications}
        notifRef={notifs.notifRef} notifications={api.notifications}
        handleMarkRead={notifs.handleMarkRead} handleMarkAllRead={notifs.handleMarkAllRead}
        setSelectedId={api.setSelectedId}
        voiceState={voice.voiceState} handleVoiceCommand={voice.handleVoiceCommand}
        briefingPlaying={voice.briefingPlaying} handleBriefing={voice.handleBriefing}
        restarting={restarting} handleRestart={handleRestart}
        fetchIssues={api.fetchIssues} fetchStats={api.fetchStats}
        fetchNotifications={api.fetchNotifications} fetchRules={api.fetchRules} fetchDeadlines={api.fetchDeadlines}
        stats={api.stats} deadlinesCount={api.deadlines.length}
      />

      {showNewMessage && (
        <NewMessageForm
          API={api.API}
          onSuccess={handleNewMessageSuccess}
          onCancel={() => setShowNewMessage(false)}
        />
      )}

      {/* Voice result toast */}
      {voice.voiceResult && (
        <div className={`px-4 py-2 text-xs border-b shrink-0 flex items-start justify-between gap-4 ${
          voice.voiceResult.error
            ? 'bg-red-950/60 border-red-800 text-red-300'
            : 'bg-green-950/60 border-green-800 text-green-300'
        }`}>
          <div>
            {voice.voiceResult.transcript && (
              <span className="text-gray-400 mr-2">"{voice.voiceResult.transcript}"</span>
            )}
            {voice.voiceResult.confirmation || voice.voiceResult.error}
          </div>
          <button onClick={() => voice.setVoiceResult(null)} className="text-gray-500 hover:text-gray-300 shrink-0">✕</button>
        </div>
      )}

      {/* Main */}
      <div className="flex flex-1 overflow-hidden">
        {activeTab === 'issues' ? (
          <>
            <IssueList
              issues={api.issues}
              selectedId={api.selectedId}
              onSelect={(id) => { api.setSelectedId(id); setMobileShowDetail(true) }}
              mobileShowDetail={mobileShowDetail}
            />
            <IssueDetail
              detail={api.detail}
              onResolve={handleResolve}
              onReopen={handleReopen}
              onPriorityChange={handlePriorityChange}
              onNoteAdd={handleNoteAdd}
              onNoteEdit={handleNoteEdit}
              onNoteDelete={handleNoteDelete}
              loading={loading}
              onMobileBack={() => setMobileShowDetail(false)}
            />
          </>
        ) : activeTab === 'calendar' ? (
          <Calendar
            deadlines={api.deadlines}
            onSelectIssue={handleCalendarSelectIssue}
          />
        ) : (
          <KnowledgeBase
            rules={api.rules}
            onDelete={handleDeleteRule}
            onUpdate={handleSaveRule}
            onAdd={handleAddRule}
          />
        )}
      </div>

      <Footer stats={api.stats} />
    </div>
  )
}
