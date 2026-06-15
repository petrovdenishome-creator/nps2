import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer
} from 'recharts'

export default function NPSChart({ data }) {
  const filtered = data.filter(d => d.nps !== null)

  if (filtered.length === 0) {
    return <div className="h-64 flex items-center justify-center text-gray-400 text-sm">Недостаточно данных для графика</div>
  }

  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis
          dataKey="date"
          tick={{ fontSize: 11, fill: '#9ca3af' }}
          tickFormatter={d => {
            const date = new Date(d)
            return `${date.getDate()}.${date.getMonth() + 1}`
          }}
          interval="preserveStartEnd"
        />
        <YAxis
          domain={[-100, 100]}
          tick={{ fontSize: 11, fill: '#9ca3af' }}
          tickFormatter={v => `${v > 0 ? '+' : ''}${v}`}
        />
        <Tooltip
          formatter={(v) => v !== null ? [`${v > 0 ? '+' : ''}${v?.toFixed(1)}`, 'NPS'] : ['—', 'NPS']}
          labelFormatter={(l) => new Date(l).toLocaleDateString('ru-RU')}
        />
        <ReferenceLine y={0} stroke="#e5e7eb" strokeDasharray="4 4" />
        <ReferenceLine y={50} stroke="#bbf7d0" strokeDasharray="4 4" label={{ value: 'Отлично', fontSize: 10, fill: '#16a34a' }} />
        <Line
          type="monotone"
          dataKey="nps"
          stroke="#6366f1"
          strokeWidth={2.5}
          dot={false}
          connectNulls={false}
          activeDot={{ r: 4 }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
