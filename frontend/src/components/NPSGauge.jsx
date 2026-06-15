export default function NPSGauge({ score }) {
  if (score === null || score === undefined) {
    return <div className="text-3xl font-bold text-gray-400">—</div>
  }

  const color = score >= 50 ? 'text-green-600' : score >= 0 ? 'text-yellow-600' : 'text-red-600'
  const bg = score >= 50 ? 'bg-green-50' : score >= 0 ? 'bg-yellow-50' : 'bg-red-50'
  const border = score >= 50 ? 'border-green-200' : score >= 0 ? 'border-yellow-200' : 'border-red-200'

  return (
    <div className={`inline-flex flex-col items-center px-4 py-2 rounded-xl border ${bg} ${border}`}>
      <span className={`text-4xl font-bold ${color}`}>{score > 0 ? '+' : ''}{Math.round(score)}</span>
      <span className="text-xs text-gray-500 mt-1">NPS</span>
    </div>
  )
}
