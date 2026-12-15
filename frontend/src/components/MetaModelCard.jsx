import { Layers, CheckCircle, XCircle } from 'lucide-react'
import ActionBadge from './ActionBadge'
import ConfidenceBar from './ConfidenceBar'
import { fmtNum } from '../utils/format'

export default function MetaModelCard({ meta, risk }) {
  if (!meta) return null

  const bgClass = {
    BUY:  'border-emerald-600/40 bg-emerald-900/10',
    SELL: 'border-red-600/40 bg-red-900/10',
    HOLD: 'border-amber-600/40 bg-amber-900/10',
  }[meta.action] || 'border-gray-700'

  return (
    <div className={`card border-2 ${bgClass} flex flex-col gap-4`}>
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 text-gray-300 text-sm font-semibold mb-1">
            <Layers size={15} />
            Meta-Model Fusion
          </div>
          <p className="text-xs text-gray-500">
            Gradient-Boosted Decision Tree fusing both agents
          </p>
        </div>
        <ActionBadge action={meta.action} size="lg" />
      </div>

      {/* Final probabilities */}
      <div className="grid grid-cols-3 gap-3">
        {Object.entries(meta.probabilities || {}).map(([k, v]) => {
          const colors = { SELL: 'text-red-400', HOLD: 'text-amber-400', BUY: 'text-emerald-400' }
          return (
            <div key={k} className="text-center bg-gray-800/50 rounded-lg p-3">
              <div className="text-xs text-gray-400 mb-1">{k}</div>
              <div className={`font-mono text-lg font-bold ${colors[k]}`}>
                {(v * 100).toFixed(1)}%
              </div>
            </div>
          )
        })}
      </div>

      {/* Confidence */}
      <ConfidenceBar value={meta.confidence} label="Decision Confidence" />

      {/* Decision margin */}
      <div className="flex items-center justify-between text-sm">
        <span className="text-gray-400">Decision Margin</span>
        <span className="font-mono font-semibold text-gray-200">
          {fmtNum(meta.decision_margin, 3)}
        </span>
      </div>

      {/* Risk signals */}
      {risk && (
        <div className="pt-3 border-t border-gray-800 grid grid-cols-2 gap-2 text-xs">
          <div>
            <span className="text-gray-500">Regime Volatility</span>
            <div className="font-mono font-semibold text-gray-200">
              {(risk.regime_volatility * 100).toFixed(1)}%
            </div>
          </div>
          <div>
            <span className="text-gray-500">Agents Agree</span>
            <div className="flex items-center gap-1 mt-0.5">
              {risk.agents_agree
                ? <CheckCircle size={14} className="text-emerald-400" />
                : <XCircle size={14} className="text-amber-400" />
              }
              <span className={risk.agents_agree ? 'text-emerald-400' : 'text-amber-400'}>
                {risk.agents_agree ? 'Yes' : 'No'}
              </span>
            </div>
          </div>
          <div className="col-span-2">
            <span className="text-gray-500">63-Day Drawdown</span>
            <div className="font-mono font-semibold text-red-400">
              {(risk.drawdown_63d * 100).toFixed(2)}%
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
