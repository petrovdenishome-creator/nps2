const PERIODS = [
  { value: '1w', label: '1 нед' },
  { value: '1m', label: '1 мес' },
  { value: '6m', label: '6 мес' },
  { value: '1y', label: '1 год' },
]

export default function PeriodSelector({ value, onChange }) {
  return (
    <div className="flex gap-1 bg-gray-100 p-1 rounded-xl">
      {PERIODS.map(p => (
        <button
          key={p.value}
          onClick={() => onChange(p.value)}
          className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
            value === p.value
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          {p.label}
        </button>
      ))}
    </div>
  )
}
