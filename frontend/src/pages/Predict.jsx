import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Loader2, RefreshCw, Zap, History, Activity,
  CheckCircle2, Clock, AlertCircle, ChevronDown,
} from 'lucide-react'
import StockSearchBar from '../components/StockSearchBar'
import AgentCard from '../components/AgentCard'
import MetaModelCard from '../components/MetaModelCard'
import PriceChart from '../components/PriceChart'
import ActionBadge from '../components/ActionBadge'
import { predict, getOHLCV, getHistory, trainModel, getTrainStatus } from '../utils/api'
import { fmtPrice, fmtPct, fmtDate } from '../utils/format'

// ── Training status banner ────────────────────────────────────────────────────
function TrainingBanner({ ticker, onReady }) {
  const [status, setStatus] = useState('checking') // checking | untrained | training | ready
  const [elapsed, setElapsed] = useState(0)
  const pollRef = useRef(null)
  const timerRef = useRef(null)

  const check = async () => {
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
  }

  useEffect(() => {
    setStatus('checking')
    setElapsed(0)
    check()
  }, [ticker])

  const startTraining = async () => {
    setStatus('training')
    setElapsed(0)
    await trainModel(ticker, false)
    // Poll every 5 seconds
    pollRef.current = setInterval(check, 5000)
    timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000)
  }

  useEffect(() => () => {
    clearInterval(pollRef.current)
    clearInterval(timerRef.current)
  }, [])

  if (status === 'checking') return null
  if (status === 'ready') return null

  if (status === 'untrained') return (
    <div className="p-4 bg-amber-900/20 border border-amber-700/40 rounded-xl flex items-center justify-between gap-4">
      <div className="flex items-center gap-3">
        <AlertCircle size={18} className="text-amber-400 flex-shrink-0" />
        <div>
          <div className="text-sm font-medium text-amber-300">Models not trained yet</div>
          <div className="text-xs text-amber-500 mt-0.5">
            Train all three models for {ticker} before getting a prediction. Takes ~2–3 min.
          </div>
        </div>
      </div>
      <button
        onClick={startTraining}
        className="flex-shrink-0 flex items-center gap-2 px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white text-sm font-medium rounded-lg transition-colors"
      >
        <Zap size={14} /> Train Now
      </button>
    </div>
  )

  if (status === 'training') return (
    <div className="p-4 bg-blue-900/20 border border-blue-700/40 rounded-xl">
      <div className="flex items-center gap-3 mb-3">
        <Loader2 size={18} className="text-blue-400 animate-spin flex-shrink-0" />
        <div>
          <div className="text-sm font-medium text-blue-300">Training in progress…</div>
          <div className="text-xs text-blue-500 mt-0.5">
            {elapsed}s elapsed — Historical Agent → Trend Agent → Meta-Model Fusion
          </div>
        </div>
      </div>
      <div className="grid grid-cols-3 gap-2 text-xs">
        {[
          { label: 'Historical Agent', desc: '2-layer GRU · 180d window' },
          { label: 'Trend Agent',      desc: '1-layer GRU · 10d window'  },
          { label: 'Meta-Model',       desc: 'XGBoost · GBT fusion'      },
        ].map(({ label, desc }, i) => (
          <div key={label} className="bg-gray-800/50 rounded-lg p-2">
            <div className={`flex items-center gap-1.5 mb-0.5 ${
              elapsed > i * 40 ? 'text-blue-300' : 'text-gray-500'
            }`}>
              {elapsed > i * 40
                ? <Loader2 size={11} className="animate-spin" />
                : <Clock size={11} />}
              <span className="font-medium">{label}</span>
            </div>
            <div className="text-gray-500">{desc}</div>
          </div>
        ))}
      </div>
    </div>
  )

  return null
}

// ── Main predict page ─────────────────────────────────────────────────────────
export default function Predict() {
  const { ticker } = useParams()
  const navigate   = useNavigate()

  const [data,    setData]    = useState(null)
  const [ohlcv,   setOhlcv]   = useState([])
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState('')
  const [ready,   setReady]   = useState(false)   // models trained flag

  const run = async (t) => {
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
        const msg = predRes.reason?.response?.data?.detail || ''
        setError(msg || 'Prediction failed.')
      }
      if (chartRes.status === 'fulfilled') setOhlcv(chartRes.value.data?.data || [])
      if (histRes.status === 'fulfilled')  setHistory(histRes.value.data || [])
    } finally {
      setLoading(false)
    }
  }

  // When ticker changes, reset and check status
  useEffect(() => {
    if (!ticker) return
    setData(null)
    setError('')
    setReady(false)

    // Check if models already exist — if yes, auto-load prediction
    getTrainStatus(ticker).then(({ data: st }) => {
      if (st.models_saved) {
        setReady(true)
        run(ticker)
      }
    }).catch(() => {})
  }, [ticker])

  if (!ticker) {
    return (
      <div className="space-y-6 max-w-2xl">
        <div>
          <h1 className="text-xl font-bold text-white mb-1">Predict</h1>
          <p className="text-gray-400 text-sm">
            Enter any NSE or BSE stock to get a three-model AI signal.
          </p>
        </div>
        <StockSearchBar onSelect={(t) => navigate(`/predict/${t}`)} />

        {/* Quick picks */}
        <div>
          <div className="text-xs text-gray-500 mb-3 uppercase tracking-wide">Popular NIFTY 50 stocks</div>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
            {[
              ['TCS.NS',        'Tata Consultancy Services', 'Technology'],
              ['RELIANCE.NS',   'Reliance Industries',       'Energy'],
              ['INFY.NS',       'Infosys',                   'Technology'],
              ['HDFCBANK.NS',   'HDFC Bank',                 'Finance'],
              ['ICICIBANK.NS',  'ICICI Bank',                'Finance'],
              ['SBIN.NS',       'State Bank of India',       'Finance'],
            ].map(([t, name, sector]) => (
              <button
                key={t}
                onClick={() => navigate(`/predict/${t}`)}
                className="card text-left hover:border-brand-600/40 hover:bg-brand-900/10 transition-all group"
              >
                <div className="font-semibold text-sm group-hover:text-brand-300 transition-colors">
                  {t.replace('.NS', '')}
                </div>
                <div className="text-xs text-gray-400 mt-0.5 truncate">{name}</div>
                <div className="text-xs text-gray-600 mt-1">{sector}</div>
              </button>
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-start gap-3 justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold text-white">{ticker}</h1>
            {data && <ActionBadge action={data.meta_model?.action} size="lg" />}
          </div>
          {data && (
            <div className="flex items-center gap-3 mt-1">
              <span className="font-mono text-lg font-semibold">{fmtPrice(data.current_price)}</span>
              <span className={`text-sm font-mono font-medium ${
                data.price_change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'
              }`}>
                {fmtPct(data.price_change_pct)} today
              </span>
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {ready && (
            <button
              onClick={() => run(ticker)}
              disabled={loading}
              className="flex items-center gap-2 px-3 py-2 bg-brand-600 hover:bg-brand-700 text-sm text-white rounded-lg transition-colors disabled:opacity-50"
            >
              {loading
                ? <Loader2 size={14} className="animate-spin" />
                : <RefreshCw size={14} />}
              Refresh
            </button>
          )}
        </div>
      </div>

      {/* Inline search */}
      <StockSearchBar
        onSelect={(t) => navigate(`/predict/${t}`)}
        placeholder="Switch stock (e.g. RELIANCE.NS)…"
      />

      {/* Training banner — shows if models not ready */}
      {ticker && !ready && (
        <TrainingBanner
          ticker={ticker}
          onReady={() => { setReady(true); run(ticker) }}
        />
      )}

      {/* Error */}
      {error && ready && (
        <div className="p-4 bg-red-900/20 border border-red-700/40 rounded-xl text-red-400 text-sm flex items-center gap-3">
          <AlertCircle size={16} className="flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Loading skeleton */}
      {loading && !data && (
        <div className="card flex items-center justify-center h-48 gap-3 text-gray-400">
          <Loader2 className="animate-spin" size={20} />
          <span className="text-sm">Running three-model analysis on {ticker}…</span>
        </div>
      )}

      {data && (
        <>
          {/* Price chart */}
          <div className="card">
            <div className="text-sm font-medium text-gray-300 mb-1">Price History — 1 Year</div>
            <div className="text-xs text-gray-500 mb-3">{ticker} · Daily OHLCV via Yahoo Finance</div>
            <PriceChart data={ohlcv} ticker={ticker} />
          </div>

          {/* Three-model cards */}
          <div className="grid md:grid-cols-3 gap-4">
            <AgentCard
              title="Historical Agent"
              subtitle="Long-horizon pattern · 180-day GRU"
              agent={data.historical_agent}
              icon={History}
            />
            <AgentCard
              title="Trend Agent"
              subtitle="Short-horizon signal · 10-day GRU"
              agent={data.trend_agent}
              icon={Activity}
            />
            <MetaModelCard
              meta={data.meta_model}
              risk={data.risk}
            />
          </div>

          {/* Feature importance */}
          {data.feature_importance && (
            <div className="card">
              <div className="text-sm font-medium text-gray-300 mb-4">
                Meta-Model Feature Importance
                <span className="ml-2 text-xs text-gray-500 font-normal">
                  What the GBT fusion relies on most
                </span>
              </div>
              <div className="space-y-2.5">
                {Object.entries(data.feature_importance)
                  .sort(([, a], [, b]) => b - a)
                  .map(([k, v]) => {
                    const pct = (v * 100).toFixed(1)
                    const labels = {
                      s_H: 'Historical Score (s_H)',
                      c_H: 'Historical Confidence (c_H)',
                      s_C: 'Trend Score (s_C)',
                      c_C: 'Trend Confidence (c_C)',
                      's_H*c_H': 'Weighted Historical',
                      's_C*c_C': 'Weighted Trend',
                      avg_score: 'Average Score',
                      disagreement: 'Agent Disagreement',
                      direction_agree: 'Direction Agreement',
                      mean_conf: 'Mean Confidence',
                      min_conf: 'Min Confidence',
                    }
                    return (
                      <div key={k} className="flex items-center gap-3">
                        <div className="w-36 text-xs text-gray-400 truncate">
                          {labels[k] || k}
                        </div>
                        <div className="flex-1 h-2 bg-gray-800 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-brand-500 rounded-full transition-all duration-700"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <div className="text-xs text-gray-400 font-mono w-10 text-right">
                          {pct}%
                        </div>
                      </div>
                    )
                  })}
              </div>
            </div>
          )}

          {/* Signal history */}
          {history.length > 0 && (
            <div className="card">
              <div className="text-sm font-medium text-gray-300 mb-3">Recent Signals for {ticker}</div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-gray-500 border-b border-gray-800">
                      <th className="text-left pb-2 font-medium">Date</th>
                      <th className="text-right pb-2 font-medium">Price</th>
                      <th className="text-center pb-2 font-medium">Signal</th>
                      <th className="text-right pb-2 font-medium">Confidence</th>
                      <th className="text-center pb-2 font-medium hidden sm:table-cell">Agents Agree</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((h, i) => (
                      <tr key={i} className="border-b border-gray-800/50 last:border-0">
                        <td className="py-2 text-gray-400">{fmtDate(h.timestamp)}</td>
                        <td className="py-2 text-right font-mono text-gray-200">
                          {fmtPrice(h.current_price)}
                        </td>
                        <td className="py-2 text-center">
                          <ActionBadge action={h.action} />
                        </td>
                        <td className="py-2 text-right font-mono text-gray-300">
                          {((h.meta_confidence || 0) * 100).toFixed(0)}%
                        </td>
                        <td className="py-2 text-center hidden sm:table-cell">
                          {h.agents_agree
                            ? <CheckCircle2 size={12} className="text-emerald-400 mx-auto" />
                            : <span className="text-gray-600">—</span>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Disclaimer */}
          <p className="text-xs text-gray-600 text-center pb-2">
            For educational purposes only · Controlled backtest-based architecture · Not financial advice
          </p>
        </>
      )}
    </div>
  )
}
