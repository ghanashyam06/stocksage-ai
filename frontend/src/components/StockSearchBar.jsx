import { useState } from 'react'
import { Search, Loader2 } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { searchStock } from '../utils/api'

const POPULAR = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS', 'ICICIBANK.NS', 'SBIN.NS']

export default function StockSearchBar({ onSelect, placeholder = 'Search NSE/BSE stock (e.g. TCS.NS)' }) {
  const [q, setQ] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!q.trim()) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const { data } = await searchStock(q.trim())
      if (data.found) {
        setResult(data)
      } else {
        setError(`No data found for "${q}". Try adding .NS (NSE) or .BO (BSE).`)
      }
    } catch {
      setError('Search failed. Check your connection.')
    } finally {
      setLoading(false)
    }
  }

  const handlePick = (ticker) => {
    setQ('')
    setResult(null)
    if (onSelect) onSelect(ticker)
    else navigate(`/predict/${ticker}`)
  }

  return (
    <div className="w-full">
      <form onSubmit={handleSearch} className="flex gap-2">
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value.toUpperCase())}
            placeholder={placeholder}
            className="w-full pl-9 pr-4 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500/30"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg flex items-center gap-2 transition-colors"
        >
          {loading ? <Loader2 size={14} className="animate-spin" /> : <Search size={14} />}
          Search
        </button>
      </form>

      {error && <p className="text-red-400 text-xs mt-2">{error}</p>}

      {result && (
        <div className="mt-2 p-3 bg-gray-800 border border-gray-700 rounded-lg flex items-center justify-between">
          <div>
            <div className="font-semibold text-sm">{result.name || result.ticker}</div>
            <div className="text-xs text-gray-400">{result.ticker} · {result.sector}</div>
          </div>
          <button
            onClick={() => handlePick(result.ticker)}
            className="px-3 py-1.5 bg-brand-600 hover:bg-brand-700 text-white text-xs font-medium rounded-lg transition-colors"
          >
            Analyse
          </button>
        </div>
      )}

      {/* Popular tickers */}
      <div className="flex flex-wrap gap-2 mt-3">
        {POPULAR.map((t) => (
          <button
            key={t}
            onClick={() => handlePick(t)}
            className="px-2.5 py-1 bg-gray-800 hover:bg-gray-700 border border-gray-700 hover:border-gray-600 text-gray-300 text-xs rounded-md transition-colors"
          >
            {t.replace('.NS', '')}
          </button>
        ))}
      </div>
    </div>
  )
}
