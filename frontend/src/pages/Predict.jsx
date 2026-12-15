import { useEffect, useState, useRef, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Loader2, RefreshCw, Zap, History, Activity,
  CheckCircle2, Clock, AlertCircle, Radio, Info,
} from 'lucide-react'
import StockSearchBar from '../components/StockSearchBar'
import AgentCard from '../components/AgentCard'
import MetaModelCard from '../components/MetaModelCard'
import PriceChart from '../components/PriceChart'
import ActionBadge from '../components/ActionBadge'
import { predict, getOHLCV, getHistory, trainModel, getTrainStatus, getLiveQuote } from '../utils/api'

const fmtINR = (v) =>
  v != null
    ? `₹${Number(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
    : '—'

const fmtPct = (v) =>
  v != null ? `${v > 0 ? '+' : ''}${Number(v).toFixed(2)}%` : '—'

const fmtDate = (d) => {
  if (!d) return '—'
  return new Date(d).toLocaleDateString('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

// ── Training banner ───────────────────────────────────────────────────────────
function TrainingBanner({ ticker, onReady }) {
  const [status,  setStatus]  = useState('checking')
  const [elapsed, setElapsed] = useState(0)
  const pollRef  = useRef(null)
  const timerRef = useRef(null)

  const check = useCallback(async () => {
    try {
      const { data } = await getTrainStatus(ticker)
      if (data.models_saved) {
        setStatus('ready')
        clearInterval(pollRef.current)
        clearInterval(timerRef.current)
        onReady()
      } else {
        setStatus((s) => s === 'checking' ? 'untrained' : s)
      }
    } catch { setStatus('untrained') }
  }, [ticker])

  useEffect(() => {
    setStatus('checking')
    setElapsed(0)
    check()
  }, [ticker])

  const startTraining = async () => {
    setStatus('training')
    setElapsed(0)
    await trainModel(ticker, false)
    pollRef.current  = setInterval(check, 5000)
    timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000)
  }

  useEffect(() => () => {
    clearInterval(pollRef.current)
    clearInterval(timerRef.current)
  }, [])

  if (status === 'checking' || status === 'ready') return null

  if (status === 'untrained') return (
    <div className="p-5 bg-amber-900/20 border border-amber-700/40 rounded-xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
      <div className="flex items-start gap-3">
        <AlertCircle size={20} className="text-amber-400 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-semibold text-amber-300">Models not trained for {ticker}</div>
          <div className="text-sm text-amber-500 mt-0.5">
            Click "Train Now" to train all 3 models. Takes ~2–3 minutes. You only need to do this once per stock.
          </div>
        </div>
      </div>
      <button onClick={startTraining}
        className="flex-shrink-0 flex items-center gap-2 px-5 py-2.5 bg-amber-600 hover:bg-amber-700 text-white text-sm font-semibold rounded-xl transition-colors shadow-lg">
        <Zap size={15} /> Train Now
      </button>
    </div>
  )

  const stages = [
    { label: 'Downloading Data', done: elapsed > 5  },
    { label: 'Historical Agent (GRU)', done: elapsed > 50 },
    { label: 'Trend Agent (GRU)',      done: elapsed > 80 },
    { label: 'Meta-Model (XGBoost)',   done: elapsed > 95 },
  ]

  return (
    <div className="p-5 bg-blue-900/20 border border-blue-700/40 rounded-xl">
      <div className="flex items-center gap-3 mb-4">
        <Loader2 size={18} className="text-blue-400 animate-spin flex-shrink-0" />
        <div>
          <div className="font-semibold text-blue-300">Training in progress for {ticker}</div>
          <div className="text-sm text-blue-500">{elapsed}s elapsed — polling every 5s…</div>
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {stages.map(({ label, done }) => (
          <div key={label}
            className={`rounded-lg p-3 border text-xs ${done
              ? 'bg-blue-900/30 border-blue-600/40 text-blue-300'
              : 'bg-gray-800/40 border-gray-700/40 text-gray-500'}`}>
            <div className="flex items-center gap-1.5 mb-1">
              {done
                ? <CheckCircle2 size={12} className="text-blue-400" />
                : <Clock size={12} />}
              <span className="font-medium">{label}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Live price ticker ─────────────────────────────────────────────────────────
function LivePrice({ ticker, initialPrice, initialChange }) {
  const [price, setPrice] = useState(initialPrice)
  const [chg,   setChg]   = useState(initialChange)
  const [pulse, setPulse] = useState(false)

  useEffect(() => {
    setPrice(initialPrice)
    setChg(initialChange)
  }, [initialPrice, initialChange])

  // Refresh live price every 60 seconds
  useEffect(() => {
    if (!ticker) return
    const id = setInterval(async () => {
      try {
        const { data } = await getLiveQuote(ticker)
        if (data.price) {
          setPrice(data.price)
          setChg(data.change_pct)
          setPulse(true)
          setTimeout(() => setPulse(false), 600)
        }
      } catch {}
    }, 60000)
    return () => clearInterval(id)
  }, [ticker])

  if (!price) return null

  return (
    <div className="flex items-baseline gap-3 flex-wrap">
      <span className={`font-mono text-3xl font-bold transition-colors duration-300 ${
        pulse ? 'text-brand-300' : 'text-white'}`}>
        {fmtINR(price)}
      </span>
      <span className={`text-base font-semibold font-mono ${
        chg >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
        {fmtPct(chg)} today
      </span>
      <div className="flex items-center gap-1 text-xs text-gray-500">
        <Radio size={10} className="text-emerald-500 animate-pulse" />
        Live
      </div>
    </div>
  )
}

// ── Accuracy info panel ───────────────────────────────────────────────────────
function AccuracyPanel() {
  const [open, setOpen] = useState(false)
  return (
    <div className="card border-brand-700/30 bg-brand-900/10">
      <button onClick={() => setOpen(!open)}
        className="flex items-center gap-2 text-sm font-medium text-brand-300 hover:text-brand-200 w-full text-left">
        <Info size={15} />
        About model accuracy & how predictions work
        <span className="ml-auto text-xs text-gray-500">{open ? 'Hide' : 'Show'}</span>
      </button>
      {open && (
        <div className="mt-4 space-y-3 text-sm text-gray-400">
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {[
              { label: 'Directional Accuracy', value: '~58%', note: 'From the paper (Table V)' },
              { label: 'F1-Score',             value: '0.583', note: 'Macro-averaged' },
              { label: 'vs Buy-and-Hold',      value: '+18%', note: 'Extra cumulative return' },
              { label: 'Sharpe Ratio',         value: '1.05', note: 'vs 0.61 passive' },
              { label: 'Max Drawdown',         value: '−14%', note: 'vs −25% passive' },
              { label: 'Win Rate',             value: '59.4%', note: 'Profitable trades' },
            ].map(({ label, value, note }) => (
              <div key={label} className="bg-gray-800/50 rounded-lg p-3">
                <div className="text-xs text-gray-500 mb-0.5">{label}</div>
                <div className="font-mono font-bold text-emerald-400 text-lg">{value}</div>
                <div className="text-xs text-gray-600">{note}</div>
              </div>
            ))}
          </div>
          <p className="text-xs text-gray-600 leading-relaxed">
            <strong className="text-gray-400">Dynamic model:</strong> Predictions are generated live each time you click Refresh.
            The 3 models (Historical GRU + Trend GRU + XGBoost Meta-Model) load from trained weights stored on disk and run inference on
            the latest market data fetched from Yahoo Finance. Accuracy numbers above are from a walk-forward backtest on 20 US equities.
            Indian stock accuracy may vary. This is <strong className="text-gray-400">not financial advice.</strong>
          </p>
          <p className="text-xs text-gray-600">
            <strong className="text-gray-400">NSE & BSE:</strong> Use <code className="text-brand-400">.NS</code> suffix for NSE
            (e.g. TCS.NS) and <code className="text-brand-400">.BO</code> for BSE (e.g. TCS.BO). Both are supported.
          </p>
        </div>
      )}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function Predict() {
  const { ticker } = useParams()
  const navigate   = useNavigate()

  const [data,    setData]    = useState(null)
  const [ohlcv,   setOhlcv]   = useState([])
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState('')
  const [ready,   setReady]   = useState(false)

  const run = useCallback(async (t) => {
    setLoading(true)
    setError('')
    try {
      const [predRes, chartRes, histRes] = await Promise.allSettled([
        predict(t),
        getOHLCV(t, 1),
        getHistory(t, 10),
      ])
      if (predRes.status === 'fulfilled') {
        setData(predRes.value.data)
        setReady(true)
      } else {
        setError(predRes.reason?.response?.data?.detail || 'Prediction failed.')
      }
      if (chartRes.status === 'fulfilled') setOhlcv(chartRes.value.data?.data || [])
      if (histRes.status === 'fulfilled')  setHistory(histRes.value.data || [])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!ticker) return
    setData(null); setError(''); setReady(false)
    getTrainStatus(ticker)
      .then(({ data: st }) => { if (st.models_saved) { setReady(true); run(ticker) } })
      .catch(() => {})
  }, [ticker])

  if (!ticker) {
    return (
      <div className="space-y-6 max-w-3xl">
        <div>
          <h1 className="text-2xl font-bold text-white mb-1">Predict</h1>
          <p className="text-gray-400">Get AI-powered BUY / HOLD / SELL signals for any NSE or BSE stock.</p>
        </div>
        <StockSearchBar onSelect={(t) => navigate(`/predict/${t}`)} />
        <AccuracyPanel />
        <div>
          <div className="text-xs text-gray-500 uppercase tracking-wide mb-3">Popular NIFTY 50 stocks</div>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {[
              ['TCS.NS',       'Tata Consultancy', 'NSE'],
              ['RELIANCE.NS',  'Reliance Industries', 'NSE'],
              ['INFY.NS',      'Infosys', 'NSE'],
              ['HDFCBANK.NS',  'HDFC Bank', 'NSE'],
              ['SBIN.NS',      'State Bank', 'NSE'],
              ['TCS.BO',       'TCS (BSE)', 'BSE'],
            ].map(([t, name, exch]) => (
              <button key={t} onClick={() => navigate(`/predict/${t}`)}
                className="card text-left hover:border-brand-600/40 hover:bg-brand-900/10 transition-all group">
                <div className="flex items-center justify-between mb-1">
                  <span className="font-semibold text-sm group-hover:text-brand-300 transition-colors">
                    {t.replace('.NS','').replace('.BO','')}
                  </span>
                  <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                    exch === 'BSE' ? 'bg-orange-900/40 text-orange-400' : 'bg-blue-900/40 text-blue-400'
                  }`}>{exch}</span>
                </div>
                <div className="text-xs text-gray-400">{name}</div>
              </button>
            ))}
          </div>
        </div>
      </div>
    )
  }

  const exchange = ticker.endsWith('.BO') ? 'BSE' : ticker.endsWith('.NS') ? 'NSE' : ''

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-start gap-3 justify-between">
        <div>
          <div className="flex items-center gap-3 flex-wrap">
            <h1 className="text-2xl font-bold text-white">{ticker}</h1>
            {exchange && (
              <span className={`text-xs px-2 py-1 rounded-md font-semibold ${
                exchange === 'BSE'
                  ? 'bg-orange-900/40 text-orange-400 border border-orange-700/40'
                  : 'bg-blue-900/40 text-blue-400 border border-blue-700/40'
              }`}>{exchange}</span>
            )}
            {data && <ActionBadge action={data.meta_model?.action} size="lg" />}
          </div>
          {data && (
            <div className="mt-1">
              <LivePrice
                ticker={ticker}
                initialPrice={data.current_price}
                initialChange={data.price_change_pct}
              />
              {data.is_live_price === false && (
                <div className="text-xs text-gray-500 mt-0.5">
                  Last close (market may be closed)
                </div>
              )}
            </div>
          )}
        </div>
        {ready && (
          <button onClick={() => run(ticker)} disabled={loading}
            className="flex items-center gap-2 px-4 py-2.5 bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold rounded-xl transition-colors disabled:opacity-50 shadow-lg">
            {loading ? <Loader2 size={15} className="animate-spin" /> : <RefreshCw size={15} />}
            Refresh Signal
          </button>
        )}
      </div>

      {/* Search bar */}
      <StockSearchBar onSelect={(t) => navigate(`/predict/${t}`)}
        placeholder="Switch stock (e.g. RELIANCE.NS or RELIANCE.BO)…" />

      {/* Training banner */}
      {ticker && !ready && (
        <TrainingBanner ticker={ticker}
          onReady={() => { setReady(true); run(ticker) }} />
      )}

      {/* Error */}
      {error && ready && (
        <div className="p-4 bg-red-900/20 border border-red-700/40 rounded-xl text-red-400 flex items-center gap-3">
          <AlertCircle size={16} className="flex-shrink-0" />
          <span className="text-sm">{error}</span>
        </div>
      )}

      {/* Loading */}
      {loading && !data && (
        <div className="card flex items-center justify-center h-56 gap-3 text-gray-400">
          <Loader2 className="animate-spin" size={22} />
          <span>Running 3-model analysis on {ticker}…</span>
        </div>
      )}

      {data && (
        <>
          {/* Price chart — taller */}
          <div className="card">
            <div className="flex items-center justify-between mb-1">
              <div>
                <div className="text-base font-semibold text-gray-200">Price History — 1 Year</div>
                <div className="text-xs text-gray-500 mt-0.5">{ticker} · Daily OHLCV via Yahoo Finance · Latest: {ohlcv.length ? (ohlcv[ohlcv.length-1].Date || ohlcv[ohlcv.length-1].date || '—') : '—'}</div>
              </div>
              {data.is_live_price && (
                <div className="flex items-center gap-1.5 text-xs text-emerald-400">
                  <Radio size={10} className="animate-pulse" />
                  Live price active
                </div>
              )}
            </div>
            <PriceChart data={ohlcv} height={380} />
          </div>

          {/* Three-model cards — taller */}
          <div className="grid md:grid-cols-3 gap-4">
            <AgentCard title="Historical Agent" subtitle="Long-horizon · 180-day GRU"
              agent={data.historical_agent} icon={History} />
            <AgentCard title="Trend Agent" subtitle="Short-horizon · 10-day GRU"
              agent={data.trend_agent} icon={Activity} />
            <MetaModelCard meta={data.meta_model} risk={data.risk} />
          </div>

          {/* Accuracy info */}
          <AccuracyPanel />

          {/* Feature importance */}
          {data.feature_importance && (
            <div className="card">
              <div className="text-base font-semibold text-gray-200 mb-1">Meta-Model Feature Importance</div>
              <div className="text-xs text-gray-500 mb-4">What the XGBoost fusion relies on most when deciding BUY/HOLD/SELL</div>
              <div className="space-y-3">
                {Object.entries(data.feature_importance)
                  .sort(([, a], [, b]) => b - a)
                  .map(([k, v]) => {
                    const pct = (v * 100).toFixed(1)
                    const labels = {
                      s_H: 'Historical Score (s_H)', c_H: 'Historical Confidence (c_H)',
                      s_C: 'Trend Score (s_C)',       c_C: 'Trend Confidence (c_C)',
                      's_H*c_H': 'Weighted Historical', 's_C*c_C': 'Weighted Trend',
                      avg_score: 'Average Score', disagreement: 'Agent Disagreement',
                      direction_agree: 'Direction Agreement', mean_conf: 'Mean Confidence',
                      min_conf: 'Min Confidence',
                    }
                    return (
                      <div key={k} className="flex items-center gap-3">
                        <div className="w-40 text-sm text-gray-400 truncate">{labels[k] || k}</div>
                        <div className="flex-1 h-2.5 bg-gray-800 rounded-full overflow-hidden">
                          <div className="h-full bg-brand-500 rounded-full transition-all duration-700"
                            style={{ width: `${pct}%` }} />
                        </div>
                        <div className="text-sm text-gray-300 font-mono w-12 text-right font-semibold">
                          {pct}%
                        </div>
                      </div>
                    )
                  })}
              </div>
            </div>
          )}

          {/* Signal history table */}
          {history.length > 0 && (
            <div className="card">
              <div className="text-base font-semibold text-gray-200 mb-4">Signal History for {ticker}</div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-gray-500 border-b border-gray-800 text-xs uppercase tracking-wide">
                      <th className="text-left pb-3 font-medium">Date & Time</th>
                      <th className="text-right pb-3 font-medium">Price</th>
                      <th className="text-center pb-3 font-medium">Signal</th>
                      <th className="text-right pb-3 font-medium">Confidence</th>
                      <th className="text-center pb-3 font-medium hidden md:table-cell">Agents Agree</th>
                      <th className="text-right pb-3 font-medium hidden md:table-cell">Regime Vol</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((h, i) => (
                      <tr key={i} className="border-b border-gray-800/50 last:border-0 hover:bg-gray-800/30 transition-colors">
                        <td className="py-3 text-gray-400 text-xs">{fmtDate(h.timestamp)}</td>
                        <td className="py-3 text-right font-mono font-semibold text-gray-200">
                          {fmtINR(h.current_price)}
                        </td>
                        <td className="py-3 text-center"><ActionBadge action={h.action} /></td>
                        <td className="py-3 text-right font-mono text-gray-300">
                          {((h.meta_confidence || 0) * 100).toFixed(0)}%
                        </td>
                        <td className="py-3 text-center hidden md:table-cell">
                          {h.agents_agree
                            ? <CheckCircle2 size={14} className="text-emerald-400 mx-auto" />
                            : <span className="text-gray-600 text-xs">No</span>}
                        </td>
                        <td className="py-3 text-right font-mono text-xs text-gray-500 hidden md:table-cell">
                          {h.regime_volatility ? `${(h.regime_volatility * 100).toFixed(1)}%` : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <p className="text-xs text-gray-600 text-center pb-4">
            Educational use only · Not financial advice · Accuracy ~58% directional
          </p>
        </>
      )}
    </div>
  )
}
