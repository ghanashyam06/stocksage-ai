import { useState } from 'react'
import { Loader2, BarChart2, TrendingUp, TrendingDown } from 'lucide-react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { runBacktest } from '../utils/api'
import { fmtPct, fmtNum, fmtDate, fmtPrice } from '../utils/format'

function MetricGrid({ data }) {
  const f = data.financial
  const c = data.classification

  const finMetrics = [
    { label: 'Cumulative Return', value: fmtPct(f.cumulative_return_pct), positive: f.cumulative_return_pct > 0 },
    { label: 'Sharpe Ratio',      value: fmtNum(f.sharpe_ratio, 3), positive: f.sharpe_ratio > 1 },
    { label: 'Sortino Ratio',     value: fmtNum(f.sortino_ratio, 3), positive: f.sortino_ratio > 1 },
    { label: 'Max Drawdown',      value: fmtPct(f.max_drawdown_pct), positive: false },
    { label: 'Win Rate',          value: fmtPct(f.win_rate_pct), positive: f.win_rate_pct > 50 },
    { label: 'Profit Factor',     value: fmtNum(f.profit_factor, 3), positive: f.profit_factor > 1 },
    { label: 'Annualised Vol',    value: fmtPct(f.annualised_volatility_pct) },
    { label: 'Final Value',       value: fmtPrice(f.final_portfolio_value), positive: true },
  ]

  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-gray-300">Financial Metrics</h3>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {finMetrics.map(({ label, value, positive }) => (
          <div key={label} className="metric-card">
            <div className="metric-label">{label}</div>
            <div className={`metric-value text-lg ${positive === true ? 'text-emerald-400' : positive === false ? 'text-red-400' : 'text-white'}`}>
              {value}
            </div>
          </div>
        ))}
      </div>

      {c && (
        <>
          <h3 className="text-sm font-semibold text-gray-300 mt-4">Classification Metrics</h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            {Object.entries(c).map(([k, v]) => (
              <div key={k} className="metric-card">
                <div className="metric-label">{k.replace(/_/g, ' ')}</div>
                <div className={`metric-value text-lg ${v > 0.58 ? 'text-emerald-400' : 'text-white'}`}>
                  {(v * 100).toFixed(1)}%
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {data.benchmark && (
        <>
          <h3 className="text-sm font-semibold text-gray-300 mt-4">vs NIFTY 50 (Benchmark)</h3>
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: 'Benchmark Return', value: fmtPct(data.benchmark.cumulative_return_pct) },
              { label: 'Benchmark Sharpe', value: fmtNum(data.benchmark.sharpe_ratio, 3) },
              { label: 'Benchmark MDD',    value: fmtPct(data.benchmark.max_drawdown_pct) },
            ].map(({ label, value }) => (
              <div key={label} className="metric-card opacity-70">
                <div className="metric-label">{label}</div>
                <div className="metric-value text-lg text-gray-300">{value}</div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

export default function Backtest() {
  const [ticker, setTicker] = useState('TCS.NS')
  const [period, setPeriod] = useState(2)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const run = async () => {
    setLoading(true)
    setError('')
    try {
      const { data } = await runBacktest(ticker, period)
      setResult(data)
    } catch (e) {
      setError(e.response?.data?.detail || 'Backtest failed.')
    } finally {
      setLoading(false)
    }
  }

  const equityCurve = result?.equity_curve || []

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-white mb-1">Backtest</h1>
        <p className="text-gray-400 text-sm">
          Walk-forward simulation: train → validate → out-of-sample test. No look-ahead.
        </p>
      </div>

      {/* Config */}
      <div className="card flex flex-wrap gap-4 items-end">
        <div className="flex-1 min-w-36">
          <label className="text-xs text-gray-400 mb-1 block">Ticker (e.g. TCS.NS)</label>
          <input
            value={ticker}
            onChange={(e) => setTicker(e.target.value.toUpperCase())}
            className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none focus:border-brand-500"
          />
        </div>
        <div>
          <label className="text-xs text-gray-400 mb-1 block">Period (years)</label>
          <select
            value={period}
            onChange={(e) => setPeriod(Number(e.target.value))}
            className="px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none"
          >
            <option value={1}>1 year</option>
            <option value={2}>2 years</option>
            <option value={3}>3 years</option>
          </select>
        </div>
        <button
          onClick={run}
          disabled={loading}
          className="flex items-center gap-2 px-5 py-2 bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium rounded-lg transition-colors disabled:opacity-50"
        >
          {loading ? <Loader2 size={14} className="animate-spin" /> : <BarChart2 size={14} />}
          Run Backtest
        </button>
      </div>

      {error && (
        <div className="p-3 bg-red-900/20 border border-red-700/40 rounded-lg text-red-400 text-sm">
          {error}
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center h-40 text-gray-500">
          <Loader2 className="animate-spin mr-2" size={20} />
          Running walk-forward backtest…
        </div>
      )}

      {result && !loading && (
        <>
          {/* Equity curve */}
          {equityCurve.length > 0 && (
            <div className="card">
              <div className="text-sm font-medium text-gray-300 mb-3">Equity Curve</div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={equityCurve} margin={{ top: 5, right: 10, bottom: 5, left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                    <XAxis
                      dataKey="date"
                      tickFormatter={(v) => {
                        const d = new Date(v)
                        return `${d.getMonth() + 1}/${d.getFullYear().toString().slice(2)}`
                      }}
                      tick={{ fontSize: 10, fill: '#6b7280' }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <YAxis
                      tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`}
                      tick={{ fontSize: 10, fill: '#6b7280' }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      formatter={(v) => [fmtPrice(v), 'Portfolio']}
                      contentStyle={{ background: '#111827', border: '1px solid #374151', borderRadius: 8 }}
                      labelStyle={{ color: '#9ca3af', fontSize: 11 }}
                    />
                    <ReferenceLine y={100000} stroke="#374151" strokeDasharray="4 4" />
                    <Line
                      type="monotone"
                      dataKey="portfolio_value"
                      stroke="#3b82f6"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Metrics */}
          <div className="card">
            <MetricGrid data={result} />
          </div>

          <p className="text-xs text-gray-600 text-center">
            Results are from a simulated backtest at 0.1% transaction cost. Past performance does not guarantee future results.
          </p>
        </>
      )}
    </div>
  )
}
