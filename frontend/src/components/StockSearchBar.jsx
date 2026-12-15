import { useState, useEffect, useRef, useCallback } from 'react'
import { Search, Loader2, TrendingUp, ArrowRight } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { getSuggestions, searchStock } from '../utils/api'

// Stocks shown as quick-pick pills
const QUICK_PICKS = [
  { t: 'RELIANCE.NS', label: 'RELIANCE' },
  { t: 'TCS.NS',      label: 'TCS'      },
  { t: 'INFY.NS',     label: 'INFY'     },
  { t: 'HDFCBANK.NS', label: 'HDFC Bank'},
  { t: 'ICICIBANK.NS',label: 'ICICI'    },
  { t: 'SBIN.NS',     label: 'SBI'      },
  { t: 'WIPRO.NS',    label: 'WIPRO'    },
  { t: 'LT.NS',       label: 'L&T'      },
]

export default function StockSearchBar({
  onSelect,
  placeholder = 'Search any stock — name or symbol (e.g. Infosys, TCS.NS, WIPRO)',
  showQuickPicks = true,
}) {
  const [q,           setQ]           = useState('')
  const [suggestions, setSuggestions] = useState([])
  const [loading,     setLoading]     = useState(false)
  const [error,       setError]       = useState('')
  const [open,        setOpen]        = useState(false)
  const navigate   = useNavigate()
  const inputRef   = useRef(null)
  const dropRef    = useRef(null)
  const debounce   = useRef(null)

  // ── Close dropdown on outside click ──────────────────────────────────────
  useEffect(() => {
    const handler = (e) => {
      if (dropRef.current && !dropRef.current.contains(e.target)) setOpen(false)
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [])

  // ── Typeahead: fetch suggestions as user types ────────────────────────────
  const fetchSuggestions = useCallback((val) => {
    clearTimeout(debounce.current)
    if (val.length < 2) { setSuggestions([]); setOpen(false); return }
    debounce.current = setTimeout(async () => {
      try {
        const { data } = await getSuggestions(val)
        setSuggestions(data.suggestions || [])
        setOpen((data.suggestions || []).length > 0)
      } catch {}
    }, 200)
  }, [])

  const handleChange = (e) => {
    const val = e.target.value.toUpperCase()
    setQ(val)
    setError('')
    fetchSuggestions(val)
  }

  // ── Navigate to a ticker ─────────────────────────────────────────────────
  const pick = (ticker) => {
    setQ('')
    setSuggestions([])
    setOpen(false)
    setError('')
    if (onSelect) onSelect(ticker)
    else navigate(`/predict/${ticker}`)
  }

  // ── On Enter / Search button ──────────────────────────────────────────────
  const handleSubmit = async (e) => {
    e.preventDefault()
    const val = q.trim()
    if (!val) return

    // If it already looks like a ticker (ends with .NS/.BO), navigate directly
    if (val.endsWith('.NS') || val.endsWith('.BO')) {
      pick(val)
      return
    }

    // If we already have suggestions, go to the top one
    if (suggestions.length > 0) {
      pick(suggestions[0].ticker)
      return
    }

    // Otherwise do a full search
    setLoading(true)
    setError('')
    try {
      const { data } = await searchStock(val)
      if (data.found && data.ticker) {
        pick(data.ticker)
      } else {
        setError(data.error || `No stock found for "${val}". Try the NSE symbol (e.g. HDFCBANK.NS).`)
      }
    } catch {
      setError('Search failed. Check your connection.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="w-full" ref={dropRef}>
      {/* Search input */}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
          <input
            ref={inputRef}
            value={q}
            onChange={handleChange}
            onFocus={() => suggestions.length > 0 && setOpen(true)}
            placeholder={placeholder}
            autoComplete="off"
            className="w-full pl-9 pr-4 py-2.5 bg-gray-800 border border-gray-700 rounded-xl text-sm text-white placeholder-gray-500 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500/30 transition-colors"
          />

          {/* Dropdown suggestions */}
          {open && suggestions.length > 0 && (
            <div className="absolute top-full left-0 right-0 mt-1 bg-gray-900 border border-gray-700 rounded-xl shadow-2xl z-50 overflow-hidden">
              {suggestions.map((s, i) => (
                <button
                  key={s.ticker}
                  type="button"
                  onClick={() => pick(s.ticker)}
                  className={`w-full flex items-center justify-between px-4 py-3 hover:bg-gray-800 transition-colors text-left ${
                    i < suggestions.length - 1 ? 'border-b border-gray-800' : ''
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 bg-brand-900/50 border border-brand-700/40 rounded-lg flex items-center justify-center">
                      <TrendingUp size={13} className="text-brand-400" />
                    </div>
                    <div>
                      <div className="text-sm font-semibold text-white">{s.name || s.ticker}</div>
                      <div className="text-xs text-gray-500">{s.ticker} · {s.sector || ''}</div>
                    </div>
                  </div>
                  <ArrowRight size={13} className="text-gray-500" />
                </button>
              ))}
            </div>
          )}
        </div>

        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold rounded-xl flex items-center gap-2 transition-colors shadow-md"
        >
          {loading ? <Loader2 size={14} className="animate-spin" /> : <Search size={14} />}
          Search
        </button>
      </form>

      {/* Error */}
      {error && (
        <div className="mt-2 p-3 bg-red-900/20 border border-red-700/30 rounded-lg text-red-400 text-xs">
          {error}
        </div>
      )}

      {/* Quick-pick pills */}
      {showQuickPicks && (
        <div className="flex flex-wrap gap-2 mt-3">
          {QUICK_PICKS.map(({ t, label }) => (
            <button
              key={t}
              type="button"
              onClick={() => pick(t)}
              className="px-3 py-1 bg-gray-800 hover:bg-gray-700 border border-gray-700 hover:border-brand-700/50 text-gray-300 hover:text-white text-xs rounded-lg transition-colors"
            >
              {label}
            </button>
          ))}
          <span className="text-xs text-gray-600 self-center ml-1">
            or type any NSE/BSE stock name
          </span>
        </div>
      )}
    </div>
  )
}
