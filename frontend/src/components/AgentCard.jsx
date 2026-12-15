import { Cell, Pie, PieChart, ResponsiveContainer } from 'recharts'
import ActionBadge from './ActionBadge'
import ConfidenceBar from './ConfidenceBar'
import { fmtNum } from '../utils/format'

const COLORS = { SELL: '#ef4444', HOLD: '#f59e0b', BUY: '#10b981' }

export default function AgentCard({ title, subtitle, agent, icon: Icon }) {
  if (!agent) return null

  const pieData = [
    { name: 'SELL', value: agent.probabilities?.SELL ?? 0 },
    { name: 'HOLD', value: agent.probabilities?.HOLD ?? 0 },
    { name: 'BUY',  value: agent.probabilities?.BUY  ?? 0 },
  ]

  return (
    <div className="card flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 text-gray-400 text-xs uppercase tracking-wide mb-1">
            {Icon && <Icon size={13} />}
            {title}
          </div>
          <p className="text-sm text-gray-500">{subtitle}</p>
        </div>
        <ActionBadge action={agent.prediction} />
      </div>

      {/* Scores */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <div className="text-xs text-gray-400 mb-1">Directional Score</div>
          <div
            className={`font-mono font-bold text-xl ${
              agent.directional_score > 0 ? 'text-emerald-400' : agent.directional_score < 0 ? 'text-red-400' : 'text-gray-400'
            }`}
          >
            {fmtNum(agent.directional_score, 3)}
          </div>
          <div className="text-xs text-gray-500">Range −1 to +1</div>
        </div>

        {/* Mini pie */}
        <div className="h-16">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={18}
                outerRadius={28}
                dataKey="value"
                strokeWidth={0}
              >
                {pieData.map((entry) => (
                  <Cell key={entry.name} fill={COLORS[entry.name]} />
                ))}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Confidence bar */}
      <ConfidenceBar value={agent.confidence} label="Agent Confidence" />

      {/* Probabilities */}
      <div className="grid grid-cols-3 gap-2 pt-1 border-t border-gray-800">
        {Object.entries(agent.probabilities || {}).map(([k, v]) => (
          <div key={k} className="text-center">
            <div className="text-xs text-gray-500">{k}</div>
            <div
              className="font-mono text-sm font-semibold"
              style={{ color: COLORS[k] }}
            >
              {(v * 100).toFixed(1)}%
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
