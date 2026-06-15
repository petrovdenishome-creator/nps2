import { LineChart, Line, ResponsiveContainer, Tooltip } from 'recharts'

export default function NPSSparkline({ data }) {
  if (!data || data.length === 0) return <div className="h-12 text-gray-300 text-xs flex items-center">Нет данных</div>

  const filtered = data.filter(d => d.nps !== null)
  if (filtered.length === 0) return <div className="h-12 text-gray-300 text-xs flex items-center">Нет данных</div>

  const lastNps = filtered[filtered.length - 1]?.nps ?? 0
  const color = lastNps >= 50 ? '#16a34a' : lastNps >= 0 ? '#ca8a04' : '#dc2626'

  return (
    <ResponsiveContainer width="100%" height={48}>
      <LineChart data={data}>
        <Line
          type="monotone"
          dataKey="nps"
          stroke={color}
          strokeWidth={2}
          dot={false}
          connectNulls={false}
        />
        <Tooltip
          formatter={(v) => v !== null ? [`${v > 0 ? '+' : ''}${v?.toFixed(0)}`, 'NPS'] : ['—', 'NPS']}
          labelFormatter={(l) => l}
          contentStyle={{ fontSize: 12 }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
