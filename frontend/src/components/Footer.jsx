export default function Footer({ stats }) {
  return (
    <footer className="px-4 py-1.5 bg-gray-900 border-t border-gray-700 text-xs text-gray-400 shrink-0">
      <div className="flex items-center gap-6">
        <span>Przetworzone: <strong className="text-gray-200">{stats.processed}</strong></span>
        <span>Reguły AI: <strong className="text-gray-200">{stats.rules}</strong></span>
        {stats.llm && stats.llm.total_cost_usd > 0 && (
          <span>Koszt API: <strong className="text-emerald-400">${stats.llm.total_cost_usd.toFixed(4)}</strong>{stats.llm.limit_usd != null && <span className="text-gray-500"> / ${stats.llm.limit_usd}</span>}</span>
        )}
        <span className="ml-auto text-gray-600">auto-refresh co 10s</span>
      </div>
    </footer>
  )
}
