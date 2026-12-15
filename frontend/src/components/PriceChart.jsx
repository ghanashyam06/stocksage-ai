import {
  ResponsiveContainer, ComposedChart, Area, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend,
} from 'recharts'
import { fmtPrice, fmtDate } from '../utils/format'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-lg p-3 text-xs shadow-xl">
      <p className="text-gray-400 mb-2">{fmtDate(label)}</p>
      {payload.map((p) => (
        <div key={p.name} className="flex justify-between gap-4">
          <span style={{ color: p.color }}>{p.name}</span>
          <span className="font-mono font-medium">
            {p.name === 'Volume' ? p.value?.toLocaleString() : fmtPrice(p.value)}
          </span>
        </div>
      ))}
    </div>
  )
}

export default function PriceChart({ data, ticker }) {
  if (!data?.length) {
    return (
      <div className="h-72 flex items-center justify-center text-gray-500 text-sm">
        No chart data available
      </div>
    )
  }

  const chartData = data.map((d) => ({
    date: d.Date || d.date,
    close: d.close ?? d.Close,
    open: d.open ?? d.Open,
    high: d.high ?? d.High,
    low: d.low ?? d.Low,
    volume: d.volume ?? d.Volume,
  }))

  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={chartData} margin={{ top: 5, right: 10, bottom: 5, left: 10 }}>
          <defs>
            <linearGradient id="priceGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
          <XAxis
            dataKey="date"
            tickFormatter={(v) => {
              const d = new Date(v)
              return `${d.getDate()}/${d.getMonth() + 1}`
            }}
            tick={{ fontSize: 10, fill: '#6b7280' }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            yAxisId="price"
            orientation="right"
            tickFormatter={(v) => `₹${(v / 1000).toFixed(1)}k`}
            tick={{ fontSize: 10, fill: '#6b7280' }}
            tickLine={false}
            axisLine={false}
            domain={['auto', 'auto']}
          />
          <YAxis
            yAxisId="vol"
            orientation="left"
            tick={{ fontSize: 10, fill: '#6b7280' }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `${(v / 1e6).toFixed(1)}M`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Bar
            yAxisId="vol"
            dataKey="volume"
            name="Volume"
            fill="#374151"
            opacity={0.5}
          />
          <Area
            yAxisId="price"
            type="monotone"
            dataKey="close"
            name="Close"
            stroke="#3b82f6"
            strokeWidth={2}
            fill="url(#priceGrad)"
            dot={false}
            activeDot={{ r: 4, fill: '#3b82f6' }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}
