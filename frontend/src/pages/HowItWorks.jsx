import { History, Activity, Layers, BarChart2, Shield, ArrowRight } from 'lucide-react'

const steps = [
  {
    icon: History,
    color: 'bg-blue-600',
    title: 'Historical Analysis Agent',
    subtitle: '2-layer GRU · 180-day window',
    description:
      'Reads long windows of OHLCV data and learns how a stock\'s trend, momentum, and volatility behave over time. Produces a directional score s_H ∈ [−1, 1] and a confidence c_H ∈ [0, 1].',
    details: [
      'Multi-horizon moving averages (20/50/100/200 day)',
      'Long-run momentum: 63-day and 252-day returns',
      'Realized volatility and drawdown statistics',
      'Relative strength vs NIFTY 50 benchmark',
    ],
  },
  {
    icon: Activity,
    color: 'bg-emerald-600',
    title: 'Current Market Trend Agent',
    subtitle: '1-layer GRU · 10-day window',
    description:
      'Monitors short-term price movement, volume imbalance, and momentum shifts. Lighter architecture with heavier dropout (0.3) to avoid overfitting noisy short-horizon signals.',
    details: [
      'Short-horizon momentum (1/3/5/10-day returns)',
      'Volume imbalance and ATR-based volatility',
      'Linear price-slope over recent window',
      'RSI-7, Stochastic, Williams %R',
    ],
  },
  {
    icon: Layers,
    color: 'bg-amber-600',
    title: 'Meta-Model Fusion',
    subtitle: 'Gradient-Boosted Trees (XGBoost)',
    description:
      'Takes the four agent outputs (s_H, c_H, s_C, c_C) and learns how to weight them. Can up-weight the Trend Agent when it is confident and the two agents disagree, or back off both toward HOLD when joint confidence is low.',
    details: [
      'Feature interactions: score × confidence for each agent',
      'Disagreement magnitude between agents',
      'Regime volatility as optional input',
      'Dead-band decision rule: τ_buy and τ_sell thresholds',
    ],
  },
  {
    icon: BarChart2,
    color: 'bg-purple-600',
    title: 'Dual Evaluation Protocol',
    subtitle: 'ML metrics + Finance metrics',
    description:
      'Reports both classification metrics (accuracy, F1, directional accuracy) and finance-specific risk-adjusted metrics (Sharpe, Sortino, drawdown, win rate, profit factor).',
    details: [
      'Accuracy, Precision, Recall, F1-score',
      'Directional Accuracy (did direction match?)',
      'Sharpe Ratio and Sortino Ratio',
      'Maximum Drawdown, Win Rate, Profit Factor',
    ],
  },
  {
    icon: Shield,
    color: 'bg-red-600',
    title: 'Risk Management Layer',
    subtitle: 'Position sizing + circuit breakers',
    description:
      'Three risk controls wrap every trade: position-size caps, volatility-scaled sizing, and a drawdown circuit breaker that forces HOLD when the running drawdown crosses a threshold.',
    details: [
      'Capital limits per position (no single-name concentration)',
      'Volatility-scaled position sizing',
      'Drawdown circuit breaker → forces HOLD',
      'Fixed 0.1% transaction cost per trade',
    ],
  },
]

export default function HowItWorks() {
  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-white mb-1">How It Works</h1>
        <p className="text-gray-400 text-sm">
          Based on the IEEE paper:{' '}
          <em>A Multi-Agent Meta-Ensemble Framework for Stock Trading Using Decoupled Trend and Historical Analysis</em>
          , MLR Institute of Technology.
        </p>
      </div>

      {/* Flow diagram */}
      <div className="card bg-gray-900/50 overflow-x-auto">
        <div className="flex items-center gap-2 text-xs text-gray-400 min-w-max">
          {['Market Data', 'Features', 'Historical Agent', 'Trend Agent', 'Meta-Model', 'BUY/HOLD/SELL', 'Backtest', 'Risk Metrics'].map((s, i) => (
            <div key={i} className="flex items-center gap-2">
              <div className="px-2 py-1 bg-gray-800 rounded text-gray-300 whitespace-nowrap">{s}</div>
              {i < 7 && <ArrowRight size={12} className="text-gray-600" />}
            </div>
          ))}
        </div>
      </div>

      {/* Steps */}
      <div className="space-y-4">
        {steps.map(({ icon: Icon, color, title, subtitle, description, details }) => (
          <div key={title} className="card flex gap-4">
            <div className={`w-10 h-10 ${color} rounded-xl flex-shrink-0 flex items-center justify-center`}>
              <Icon size={18} className="text-white" />
            </div>
            <div className="flex-1">
              <div className="font-semibold text-white text-sm">{title}</div>
              <div className="text-xs text-gray-500 mb-2">{subtitle}</div>
              <p className="text-sm text-gray-400 mb-3">{description}</p>
              <ul className="space-y-1">
                {details.map((d) => (
                  <li key={d} className="text-xs text-gray-500 flex gap-2">
                    <span className="text-gray-600 mt-0.5">•</span>
                    {d}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ))}
      </div>

      {/* Key results teaser */}
      <div className="card border-brand-700/40 bg-brand-900/10">
        <h3 className="font-semibold text-sm text-white mb-3">Key Results from the Paper</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
          {[
            { label: 'Accuracy', value: '58.4%', note: 'Meta-Model vs 54.2% single-agent' },
            { label: 'Cumulative Return', value: '49.6%', note: 'vs 31.4% Buy-and-Hold' },
            { label: 'Sharpe Ratio', value: '1.05', note: 'vs 0.61 Buy-and-Hold' },
            { label: 'Sortino Ratio', value: '1.42', note: 'downside-adjusted' },
            { label: 'Max Drawdown', value: '−14.2%', note: 'vs −24.8% Buy-and-Hold' },
            { label: 'Win Rate', value: '59.4%', note: 'profitable trades' },
          ].map(({ label, value, note }) => (
            <div key={label} className="bg-gray-800/50 rounded-lg p-3">
              <div className="text-xs text-gray-400">{label}</div>
              <div className="font-mono font-bold text-emerald-400 text-lg">{value}</div>
              <div className="text-xs text-gray-500">{note}</div>
            </div>
          ))}
        </div>
        <p className="text-xs text-gray-600 mt-3">
          Results are from the paper's controlled backtest on 20 US equities. Indian stock results may vary.
        </p>
      </div>
    </div>
  )
}
