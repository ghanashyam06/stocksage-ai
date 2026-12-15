import { useState } from 'react'
import { Loader2, BarChart2, TrendingUp, TrendingDown, Info } from 'lucide-react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine, Legend,
} from 'recharts'
import { runBacktest } from '../utils/api'

const fmtINR = (v) => v != null
  ? `₹${Number(v).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
  : '—'

const fmtPct = (v, d = 2) => v != null
  ? `${v > 0 ? '+' : ''}${Number(v).toFixed(d)}%`
  : '—'

const fmtNum = (v, d = 3) => v != null ? Number(v).toFixed(d) : '—'

const fmtXDate = (d) => {
  if (!d) return ''
  // Handle both "2026-12-15" and "2026-12-15T00:00:00" and integers
  const s = String(d)
  // Extract YYYY-MM-DD portion regardless of what comes after
  const match = s.match(/^(\d{4})-(\d{2})-(\d{2})/)
  if (!match) return s
  const [, yr, mo, dy] = match
  const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
  return `${dy} ${months[parseInt(mo, 10) - 1]}`
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-xl p-3 text-xs shadow-xl min-w-[160px]">
      <p className="text-gray-400 mb-2">{fmtXDate(label)}</p>
      {payload.map((p) => (
        <div key={p.name} className="flex justify-between gap-4">
          <span style={{ color: p.color }}>{p.name}</span>
          <span className="font-mono font-semibold">{fmtINR(p.value)}</span>
        </div>
      ))}
    </div>
  )
}

function MetricCard({ label, value, positive, note }) {
  return (
    <div className="card">
      <div className="text-xs text-gray-400 uppercase tracking-wide mb-1">{label}</div>
      <div className={`text-2xl font-bold font-mono ${
        positive === true ? 'text-emerald-400'
        : positive === false ? 'text-red-400'
        : 'text-white'}`}>
        {value}
      </div>
      {note && <div className="text-xs text-gray-600 mt-1">{note}</div>}
    </div>
  )
}

export default function Backtest() {
  const [ticker, setTicker] = useState('TCS.NS')
  const [period, setPeriod] = useState(2)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error,  setError]  = useState('')

  const run = async () => {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const { data } = await runBacktest(ticker.trim().toUpperCase(), period)
      setResult(data)
    } catch (e) {
      const msg = e.response?.data?.detail || e.message || 'Backtest failed.'
      setError(msg.includes('train') || msg.includes('loaded')
        ? `Models not trained yet for ${ticker}. Go to Predict → search the stock → click "Train Now" first.`
        : msg)
    } finally {
      setLoading(false)
    }
  }

  const f = result?.financial || {}
  const c = result?.classification || {}
  const b = result?.benchmark || {}
  const eq = result?.equity_curve || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white mb-1">Backtest</h1>
        <p className="text-gray-400">
          Walk-forward simulation: trains on historical data, validates, then tests on out-of-sample period. No look-ahead.
        </p>
      </div>

      {/* Config */}
      <div className="card flex flex-wrap gap-4 items-end">
        <div className="flex-1 min-w-44">
          <label className="text-xs text-gray-400 mb-1.5 block font-medium uppercase tracking-wide">
            Ticker (NSE or BSE)
          </label>
          <input
            value={ticker}
            onChange={(e) => setTicker(e.target.value.toUpperCase())}
            placeholder="e.g. TCS.NS or TCS.BO"
            className="w-full px-3 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500/30"
          />
          <div className="text-xs text-gray-600 mt-1">
            Use .NS for NSE · .BO for BSE
          </div>
        </div>
        <div>
          <label className="text-xs text-gray-400 mb-1.5 block font-medium uppercase tracking-wide">
            Period
          </label>
          <select value={period} onChange={(e) => setPeriod(Number(e.target.value))}
            className="px-3 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none">
            <option value={1}>1 year</option>
            <option value={2}>2 years</option>
            <option value={3}>3 years</option>
          </select>
        </div>
        <button onClick={run} disabled={loading}
          className="flex items-center gap-2 px-6 py-2.5 bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold rounded-xl transition-colors disabled:opacity-50 shadow-lg">
          {loading ? <Loader2 size={15} className="animate-spin" /> : <BarChart2 size={15} />}
          Run Backtest
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="p-4 bg-red-900/20 border border-red-700/40 rounded-xl text-red-400 text-sm">
          {error}
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="card flex items-center justify-center h-48 gap-3 text-gray-400">
          <Loader2 className="animate-spin" size={22} />
          <span>Running vectorised backtest on {ticker}…</span>
        </div>
      )}

      {result && !loading && (
        <>
          {/* Equity curve — tall */}
          {eq.length > 0 && (
            <div className="card">
              <div className="text-base font-semibold text-gray-200 mb-1">Portfolio Equity Curve</div>
              <div className="text-xs text-gray-500 mb-4">
                {ticker} · Starting capital ₹1,00,000 · 0.1% transaction cost per trade
              </div>
              <div style={{ height: 360 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={eq} margin={{ top: 8, right: 20, bottom: 8, left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" vertical={false} />
                    <XAxis dataKey="date" tickFormatter={fmtXDate}
                      tick={{ fontSize: 11, fill: '#9ca3af' }}
                      tickLine={false} axisLine={false} interval={Math.floor(eq.length / 8)} />
                    <YAxis tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`}
                      tick={{ fontSize: 11, fill: '#9ca3af' }}
                      tickLine={false} axisLine={false} width={56} />
                    <Tooltip content={<CustomTooltip />} />
                    <ReferenceLine y={100000} stroke="#374151" strokeDasharray="4 4"
                      label={{ value: 'Start', fill: '#6b7280', fontSize: 10, position: 'insideTopLeft' }} />
                    <Line type="monotone" dataKey="portfolio_value" name="Portfolio"
                      stroke="#3b82f6" strokeWidth={2.5} dot={false}
                      activeDot={{ r: 5, fill: '#3b82f6', stroke: '#fff', strokeWidth: 2 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Financial metrics */}
          <div>
            <div className="text-sm font-semibold text-gray-300 mb-3 uppercase tracking-wide">Financial Performance</div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <MetricCard label="Cumulative Return" value={fmtPct(f.cumulative_return_pct)}
                positive={f.cumulative_return_pct > 0}
                note={b.cumulative_return_pct != null ? `Benchmark: ${fmtPct(b.cumulative_return_pct)}` : null} />
              <MetricCard label="Sharpe Ratio" value={fmtNum(f.sharpe_ratio)}
                positive={f.sharpe_ratio > 1}
                note={b.sharpe_ratio != null ? `Benchmark: ${fmtNum(b.sharpe_ratio)}` : null} />
              <MetricCard label="Sortino Ratio" value={fmtNum(f.sortino_ratio)}
                positive={f.sortino_ratio > 1} note="Downside-adjusted" />
              <MetricCard label="Max Drawdown" value={fmtPct(f.max_drawdown_pct)}
                positive={false}
                note={b.max_drawdown_pct != null ? `Benchmark: ${fmtPct(b.max_drawdown_pct)}` : null} />
              <MetricCard label="Win Rate" value={fmtPct(f.win_rate_pct)}
                positive={f.win_rate_pct > 50} note="Profitable days" />
              <MetricCard label="Profit Factor" value={fmtNum(f.profit_factor)}
                positive={f.profit_factor > 1} note="Gross profit / loss" />
              <MetricCard label="Annual Volatility" value={fmtPct(f.annualised_volatility_pct)}
                note="Lower = more stable" />
              <MetricCard label="Final Value" value={fmtINR(f.final_portfolio_value)}
                positive={f.final_portfolio_value > 100000}
                note={`From ${fmtINR(f.initial_capital)}`} />
            </div>
          </div>

          {/* ML classification metrics */}
          {Object.keys(c).length > 0 && (
            <div>
              <div className="text-sm font-semibold text-gray-300 mb-3 uppercase tracking-wide">
                Classification Metrics (BUY/HOLD/SELL accuracy)
              </div>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {Object.entries(c).map(([k, v]) => (
                  <MetricCard key={k}
                    label={k.replace(/_/g, ' ')}
                    value={`${(v * 100).toFixed(1)}%`}
                    positive={v > 0.55} />
                ))}
              </div>
              <div className="mt-3 p-3 bg-gray-800/40 rounded-lg text-xs text-gray-500">
                <strong className="text-gray-400">What this means:</strong> The model predicted the correct direction
                (BUY/HOLD/SELL) {((c.directional_accuracy || 0) * 100).toFixed(1)}% of the time on out-of-sample data.
                ~58% directional accuracy is the target from the paper (Table V). Random chance is ~33% for a 3-class problem.
              </div>
            </div>
          )}

          <p className="text-xs text-gray-600 text-center">
            Simulated backtest · 0.1% transaction cost · Past performance ≠ future results
          </p>
        </>
      )}
    </div>
  )
}
