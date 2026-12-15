import {
  ResponsiveContainer, ComposedChart, Area, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend, ReferenceLine,
} from 'recharts'

const fmtINR = (v) =>
  v != null
    ? `₹${Number(v).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
    : '—'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-xl p-3 text-xs shadow-2xl min-w-[160px]">
      <p className="text-gray-400 mb-2 font-medium">{label}</p>
      {payload.map((p) => (
        <div key={p.name} className="flex justify-between gap-6">
          <span style={{ color: p.color }}>{p.name}</span>
          <span className="font-mono font-semibold">
            {p.name === 'Volume'
              ? `${(p.value / 1e6).toFixed(2)}M`
              : fmtINR(p.value)}
          </span>
        </div>
      ))}
    </div>
  )
}

const fmtXDate = (d) => {
  if (!d) return ''
  const s = String(d)
  const match = s.match(/^(\d{4})-(\d{2})-(\d{2})/)
  if (!match) return s
  const [, , mo, dy] = match
  const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
  return `${dy} ${months[parseInt(mo, 10) - 1]}`
}

export default function PriceChart({ data, height = 320 }) {
  if (!data?.length) {
    return (
      <div
        className="flex items-center justify-center text-gray-500 text-sm"
        style={{ height }}
      >
        No chart data available
      </div>
    )
  }

  const chartData = data.map((d) => ({
    date:   d.Date || d.date,
    close:  d.close ?? d.Close,
    open:   d.open  ?? d.Open,
    high:   d.high  ?? d.High,
    low:    d.low   ?? d.Low,
    volume: d.volume ?? d.Volume,
  }))

  // X-axis: show every ~20th label to avoid crowding
  const tickCount = Math.max(1, Math.floor(chartData.length / 20))

  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={chartData} margin={{ top: 8, right: 16, bottom: 8, left: 8 }}>
          <defs>
            <linearGradient id="priceGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.02} />
            </linearGradient>
          </defs>

          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" vertical={false} />

          <XAxis
            dataKey="date"
            tickFormatter={fmtXDate}
            tick={{ fontSize: 11, fill: '#9ca3af' }}
            tickLine={false}
            axisLine={false}
            interval={tickCount}
            minTickGap={40}
          />

          <YAxis
            yAxisId="price"
            orientation="right"
            tickFormatter={(v) => `₹${(v / 1000).toFixed(1)}k`}
            tick={{ fontSize: 11, fill: '#9ca3af' }}
            tickLine={false}
            axisLine={false}
            domain={['auto', 'auto']}
            width={60}
          />

          <YAxis
            yAxisId="vol"
            orientation="left"
            tick={{ fontSize: 10, fill: '#6b7280' }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `${(v / 1e6).toFixed(0)}M`}
            width={40}
          />

          <Tooltip content={<CustomTooltip />} />

          <Bar
            yAxisId="vol"
            dataKey="volume"
            name="Volume"
            fill="#374151"
            opacity={0.6}
            radius={[2, 2, 0, 0]}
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
            activeDot={{ r: 5, fill: '#3b82f6', strokeWidth: 2, stroke: '#fff' }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}
