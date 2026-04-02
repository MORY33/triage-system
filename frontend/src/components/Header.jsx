const NOTIF_ICONS = {
  AUTO_ESCALATION: '⚡',
  DEADLINE_WARNING: '📅',
  NEW_RELATED_MESSAGE: '🔗',
  FEEDBACK_LEARNED: '🧠',
}

export default function Header({
  activeTab, setActiveTab,
  openCount, criticalCount, unreadCount,
  showNewMessage, setShowNewMessage,
  showNotifications, setShowNotifications, notifRef, notifications,
  handleMarkRead, handleMarkAllRead, setSelectedId,
  voiceState, handleVoiceCommand, briefingPlaying, handleBriefing,
  restarting, handleRestart,
  fetchIssues, fetchStats, fetchNotifications, fetchRules, fetchDeadlines,
  stats, deadlinesCount,
}) {
  return (
    <header className="flex items-center justify-between px-4 py-2 bg-gray-900 border-b border-gray-700 shrink-0">
      <div className="flex items-center gap-4">
        <span className="font-bold text-white text-base">Nava Triage</span>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setActiveTab('issues')}
            className={`px-3 py-1 text-xs rounded border transition-colors ${
              activeTab === 'issues'
                ? 'bg-gray-700 border-gray-500 text-white'
                : 'bg-transparent border-transparent text-gray-500 hover:text-gray-300'
            }`}
          >
            Zgłoszenia
            {openCount > 0 && (
              <span className={`ml-1.5 font-mono ${criticalCount > 0 ? 'text-red-400' : 'text-gray-400'}`}>
                {openCount}
              </span>
            )}
          </button>
          <button
            onClick={() => { setActiveTab('knowledge'); fetchRules() }}
            className={`px-3 py-1 text-xs rounded border transition-colors ${
              activeTab === 'knowledge'
                ? 'bg-gray-700 border-gray-500 text-white'
                : 'bg-transparent border-transparent text-gray-500 hover:text-gray-300'
            }`}
          >
            Baza wiedzy
            {stats.rules > 0 && (
              <span className="ml-1.5 font-mono text-gray-400">{stats.rules}</span>
            )}
          </button>
          <button
            onClick={() => { setActiveTab('calendar'); fetchDeadlines() }}
            className={`px-3 py-1 text-xs rounded border transition-colors ${
              activeTab === 'calendar'
                ? 'bg-gray-700 border-gray-500 text-white'
                : 'bg-transparent border-transparent text-gray-500 hover:text-gray-300'
            }`}
          >
            Kalendarz
            {deadlinesCount > 0 && (
              <span className="ml-1.5 font-mono text-gray-400">{deadlinesCount}</span>
            )}
          </button>
        </div>
      </div>
      <div className="flex items-center gap-2">
        {/* New message button */}
        <button
          onClick={() => setShowNewMessage(v => !v)}
          className={`px-3 py-1 text-xs rounded border transition-colors ${
            showNewMessage
              ? 'bg-blue-700 border-blue-500 text-white'
              : 'bg-gray-700 hover:bg-gray-600 border-gray-600'
          }`}
          title="Dodaj nowe zgłoszenie"
        >
          + Nowe
        </button>

        {/* Bell notifications */}
        <div className="relative" ref={notifRef}>
          <button
            onClick={() => setShowNotifications(v => !v)}
            className={`px-3 py-1 text-xs rounded border transition-colors relative ${
              unreadCount > 0
                ? 'bg-yellow-900/60 border-yellow-600 text-yellow-300'
                : 'bg-gray-700 hover:bg-gray-600 border-gray-600'
            }`}
            title="Powiadomienia"
          >
            🔔{unreadCount > 0 && (
              <span className="ml-1 bg-red-500 text-white text-xs rounded-full px-1 font-bold">
                {unreadCount}
              </span>
            )}
          </button>
          {showNotifications && (
            <div className="absolute right-0 top-8 w-80 bg-gray-900 border border-gray-600 rounded-md shadow-xl z-50">
              <div className="flex items-center justify-between px-3 py-2 border-b border-gray-700">
                <span className="text-xs font-semibold text-gray-300">Powiadomienia</span>
                {notifications.length > 0 && (
                  <button
                    onClick={handleMarkAllRead}
                    className="text-xs text-blue-400 hover:text-blue-300"
                  >
                    Odczytaj wszystkie
                  </button>
                )}
              </div>
              {notifications.length === 0 ? (
                <div className="p-4 text-xs text-gray-500 text-center">Brak nowych powiadomień</div>
              ) : (
                <div className="max-h-72 overflow-y-auto">
                  {notifications.map(n => (
                    <div
                      key={n.id}
                      className="flex items-start gap-2 px-3 py-2 border-b border-gray-800 hover:bg-gray-800"
                    >
                      <span className="shrink-0 mt-0.5">{NOTIF_ICONS[n.type] || '📌'}</span>
                      <div className="flex-1 min-w-0">
                        <div className="text-xs text-gray-200 leading-snug">{n.message}</div>
                        {n.issue_id && (
                          <button
                            onClick={() => { setSelectedId(n.issue_id); setShowNotifications(false) }}
                            className="text-xs text-blue-400 hover:underline mt-0.5"
                          >
                            Przejdź do #{n.issue_id}
                          </button>
                        )}
                      </div>
                      <button
                        onClick={() => handleMarkRead(n.id)}
                        className="shrink-0 text-gray-600 hover:text-gray-400 text-xs"
                        title="Odczytaj"
                      >
                        ✕
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <button
          onClick={handleVoiceCommand}
          disabled={voiceState === 'processing'}
          title="Polecenie głosowe"
          className={`px-3 py-1 text-xs rounded border transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
            voiceState === 'recording'
              ? 'bg-red-700 hover:bg-red-600 border-red-500 animate-pulse'
              : voiceState === 'processing'
              ? 'bg-gray-600 border-gray-500 cursor-wait'
              : 'bg-gray-700 hover:bg-gray-600 border-gray-600'
          }`}
        >
          {voiceState === 'recording' ? '⏹ Zatrzymaj' : voiceState === 'processing' ? '⏳ Przetwarzam...' : '🎙️ Polecenie'}
        </button>
        <button
          onClick={handleBriefing}
          disabled={briefingPlaying}
          className="px-3 py-1 text-xs bg-indigo-700 hover:bg-indigo-600 disabled:opacity-50 disabled:cursor-not-allowed rounded border border-indigo-600 transition-colors"
        >
          {briefingPlaying ? '⏳ Ładuję...' : '🎧 Odprawa'}
        </button>
        <button
          onClick={handleRestart}
          disabled={true}
          className="px-3 py-1 text-xs bg-gray-700 hover:bg-gray-600 disabled:opacity-50 disabled:cursor-not-allowed rounded border border-gray-600 transition-colors"
          title="Uruchom triage ponownie i odśwież dane"
        >
          {restarting ? '⏳ Restart...' : '↺ Restart'}
        </button>
        <button
          onClick={() => { fetchIssues(); fetchStats(); fetchNotifications(); fetchDeadlines() }}
          className="px-3 py-1 text-xs bg-gray-700 hover:bg-gray-600 rounded border border-gray-600 transition-colors"
        >
          Odśwież
        </button>
      </div>
    </header>
  )
}
