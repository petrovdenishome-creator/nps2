export default function SummaryAlert({ summaries }) {
  const anomalies = summaries.filter(s => s.is_anomaly)
  const normal = summaries.filter(s => !s.is_anomaly)

  if (summaries.length === 0) {
    return (
      <div className="text-gray-400 text-sm text-center py-8">
        Ежедневные сводки пока недоступны. Запустите анализ вручную.
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {anomalies.map(s => (
        <div key={s.id} className="bg-red-50 border border-red-200 rounded-xl p-4">
          <div className="flex items-start gap-3">
            <span className="text-xl">⚠️</span>
            <div className="flex-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-red-800">{s.product_name}</span>
                <span className="text-xs text-red-500">{new Date(s.date).toLocaleDateString('ru-RU')}</span>
              </div>
              <p className="text-sm text-red-700 mt-1 font-medium">{s.anomaly_reason}</p>
              <p className="text-sm text-red-600 mt-1">{s.summary_text}</p>
            </div>
          </div>
        </div>
      ))}

      {normal.map(s => (
        <div key={s.id} className="bg-white border border-gray-100 rounded-xl p-4">
          <div className="flex items-center justify-between mb-1">
            <span className="font-medium text-gray-800 text-sm">{s.product_name}</span>
            <div className="flex items-center gap-2">
              {s.nps_score !== null && (
                <span className={`text-sm font-bold ${s.nps_score >= 50 ? 'text-green-600' : s.nps_score >= 0 ? 'text-yellow-600' : 'text-red-600'}`}>
                  NPS {s.nps_score > 0 ? '+' : ''}{Math.round(s.nps_score)}
                </span>
              )}
              <span className="text-xs text-gray-400">{new Date(s.date).toLocaleDateString('ru-RU')}</span>
            </div>
          </div>
          <p className="text-xs text-gray-500">{s.summary_text}</p>
        </div>
      ))}
    </div>
  )
}
