import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { TrendingUp, TrendingDown, Minus, ArrowRight, Loader2 } from 'lucide-react'
import StockSearchBar from '../components/StockSearchBar'
import { getWatchlist, predict } from '../utils/api'
import { fmtPrice, fmtPct, fmtDate } from '../utils/format'
import ActionBadge from '../components/ActionBadge'

function StatCard({ label, value, sub, positive }) {
  return (
    <div className="metric-card">
      <div className="metric-label">{label}</div>
      <div className={`metric-value ${positive === true ? 'text-emerald-400' : positive === false ? 'text-red-400' : 'text-white'}`}>
        {value}
      </div>
      {sub && <div className="text-xs text-gray-500">{sub}</div>}
    </div>
  )
}

export default function Dashboard() {
  const [watchlist, setWatchlist] = useState([])
  const [predictions, setPredictions] = useState({})
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getWatchlist()
      .then(({ data }) => {
        setWatchlist(data || [])
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [])

  // Load a few quick predictions in the background
  useEffect(() => {
    if (!watchlist.length) return
    const top = watchlist.slice(0, 5)
    top.forEach(({ ticker }) => {
      predict(ticker)
        .then(({ data }) => setPredictions((prev) => ({ ...prev, [ticker]: data })))
        .catch(() => {})
    })
  }, [watchlist])

  const buys  = Object.values(predictions).filter((p) => p?.meta_model?.action === 'BUY').length
  const sells = Object.values(predictions).filter((p) => p?.meta_model?.action === 'SELL').length
  const holds = Object.values(predictions).filter((p) => p?.meta_model?.action === 'HOLD').length

  return (
    <div className="space-y-6">
      {/* Hero */}
      <div className="card bg-gradient-to-br from-brand-900/40 to-gray-900 border-brand-700/40">
        <h1 className="text-2xl font-bold text-white mb-1">StockSage AI</h1>
        <p className="text-gray-400 text-sm mb-4">
          Three-model AI system for Indian stocks — Historical Agent + Trend Agent + Meta-Model Fusion
        </p>
        <StockSearchBar />
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard label="Watchlist" value={watchlist.length} sub="stocks tracked" />
        <StatCard label="BUY Signals" value={buys} sub="right now" positive={buys > 0} />
        <StatCard label="SELL Signals" value={sells} sub="right now" positive={sells === 0} />
        <StatCard label="HOLD" value={holds} sub="right now" />
      </div>

      {/* Watchlist predictions */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-semibold text-gray-200">Watchlist Signals</h2>
          <Link to="/watchlist" className="text-brand-400 text-sm flex items-center gap-1 hover:text-brand-300">
            Manage <ArrowRight size={13} />
          </Link>
        </div>

        {loading ? (
          <div className="flex items-center justify-center h-32 text-gray-500">
            <Loader2 className="animate-spin mr-2" size={18} /> Loading watchlist…
          </div>
        ) : (
          <div className="space-y-2">
            {watchlist.slice(0, 10).map(({ ticker, name }) => {
              const pred = predictions[ticker]
              return (
                <Link
                  key={ticker}
                  to={`/predict/${ticker}`}
                  className="card flex items-center justify-between hover:border-gray-600 transition-colors group"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 bg-gray-800 rounded-lg flex items-center justify-center text-xs font-bold text-brand-400">
                      {ticker.replace('.NS', '').replace('.BO', '').slice(0, 3)}
                    </div>
                    <div>
                      <div className="font-medium text-sm text-white group-hover:text-brand-300 transition-colors">
                        {name || ticker}
                      </div>
                      <div className="text-xs text-gray-500">{ticker}</div>
                    </div>
                  </div>

                  <div className="flex items-center gap-4">
                    {pred ? (
                      <>
                        <div className="text-right hidden sm:block">
                          <div className="font-mono text-sm font-semibold">{fmtPrice(pred.current_price)}</div>
                          <div className={`text-xs font-mono ${pred.price_change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                            {fmtPct(pred.price_change_pct)}
                          </div>
                        </div>
                        <ActionBadge action={pred.meta_model?.action} />
                      </>
                    ) : (
                      <Loader2 size={14} className="animate-spin text-gray-500" />
                    )}
                    <ArrowRight size={14} className="text-gray-600 group-hover:text-gray-400 transition-colors" />
                  </div>
                </Link>
              )
            })}
          </div>
        )}
      </div>

      {/* How it works teaser */}
      <div className="card border-dashed border-gray-700">
        <div className="flex items-center gap-4">
          <div className="flex -space-x-2">
            {['H', 'T', 'M'].map((l, i) => (
              <div
                key={l}
                className="w-10 h-10 rounded-full border-2 border-gray-900 flex items-center justify-center text-xs font-bold"
                style={{ background: ['#1d4ed8', '#059669', '#d97706'][i], zIndex: 3 - i }}
              >
                {l}
              </div>
            ))}
          </div>
          <div>
            <div className="font-semibold text-sm">3-Model Architecture</div>
            <div className="text-xs text-gray-400">
              Historical Agent → Trend Agent → Meta-Model Fusion → BUY / HOLD / SELL
            </div>
          </div>
          <Link
            to="/how-it-works"
            className="ml-auto text-brand-400 text-sm flex items-center gap-1 hover:text-brand-300 whitespace-nowrap"
          >
            Learn more <ArrowRight size={13} />
          </Link>
        </div>
      </div>
    </div>
  )
}
