import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Trash2, Loader2, TrendingUp } from 'lucide-react'
import { getWatchlist, addWatchlist, removeWatchlist, getDefaultWatchlist } from '../utils/api'

export default function Watchlist() {
  const [items, setItems] = useState([])
  const [ticker, setTicker] = useState('')
  const [name, setName] = useState('')
  const [loading, setLoading] = useState(true)
  const [adding, setAdding] = useState(false)

  const load = () =>
    getWatchlist()
      .then(({ data }) => setItems(data || []))
      .finally(() => setLoading(false))

  useEffect(() => { load() }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    if (!ticker.trim()) return
    setAdding(true)
    try {
      await addWatchlist(ticker.trim().toUpperCase(), name.trim())
      setTicker('')
      setName('')
      load()
    } finally {
      setAdding(false)
    }
  }

  const handleRemove = async (t) => {
    await removeWatchlist(t)
    load()
  }

  const seedDefault = async () => {
    setLoading(true)
    const { data } = await getDefaultWatchlist()
    for (const t of data.tickers) {
      await addWatchlist(t)
    }
    load()
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-white mb-1">Watchlist</h1>
        <p className="text-gray-400 text-sm">Track stocks you want to monitor with AI signals.</p>
      </div>

      {/* Add form */}
      <form onSubmit={handleAdd} className="card flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-32">
          <label className="text-xs text-gray-400 mb-1 block">Ticker (e.g. TCS.NS)</label>
          <input
            value={ticker}
            onChange={(e) => setTicker(e.target.value.toUpperCase())}
            placeholder="RELIANCE.NS"
            className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none focus:border-brand-500"
            required
          />
        </div>
        <div className="flex-1 min-w-32">
          <label className="text-xs text-gray-400 mb-1 block">Label (optional)</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Reliance Industries"
            className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none focus:border-brand-500"
          />
        </div>
        <button
          type="submit"
          disabled={adding}
          className="flex items-center gap-2 px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium rounded-lg transition-colors disabled:opacity-50"
        >
          {adding ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />}
          Add
        </button>
      </form>

      {/* List */}
      {loading ? (
        <div className="flex items-center justify-center h-32 text-gray-500">
          <Loader2 className="animate-spin mr-2" size={18} /> Loading…
        </div>
      ) : items.length === 0 ? (
        <div className="card border-dashed border-gray-700 text-center py-10">
          <TrendingUp size={28} className="text-gray-600 mx-auto mb-3" />
          <p className="text-gray-400 text-sm mb-4">Your watchlist is empty.</p>
          <button
            onClick={seedDefault}
            className="px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium rounded-lg transition-colors"
          >
            Add NIFTY 50 Sample
          </button>
        </div>
      ) : (
        <div className="space-y-2">
          {items.map(({ ticker: t, name: n, added_at }) => (
            <div key={t} className="card flex items-center justify-between">
              <Link to={`/predict/${t}`} className="flex items-center gap-3 hover:text-brand-300 transition-colors">
                <div className="w-9 h-9 bg-gray-800 rounded-lg flex items-center justify-center text-xs font-bold text-brand-400">
                  {t.replace('.NS', '').replace('.BO', '').slice(0, 3)}
                </div>
                <div>
                  <div className="font-medium text-sm">{n || t}</div>
                  <div className="text-xs text-gray-500">{t}</div>
                </div>
              </Link>
              <div className="flex items-center gap-3">
                <span className="text-xs text-gray-500 hidden sm:block">
                  {added_at ? new Date(added_at).toLocaleDateString('en-IN') : ''}
                </span>
                <Link
                  to={`/predict/${t}`}
                  className="px-3 py-1.5 bg-brand-600/20 hover:bg-brand-600/40 border border-brand-600/30 text-brand-400 text-xs rounded-lg transition-colors"
                >
                  Analyse
                </Link>
                <button
                  onClick={() => handleRemove(t)}
                  className="p-1.5 text-gray-500 hover:text-red-400 transition-colors"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
