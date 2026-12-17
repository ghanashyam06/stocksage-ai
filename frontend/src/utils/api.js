import axios from 'axios'

// In production (Vercel), set VITE_API_URL=https://stocksage-backend.onrender.com
// In development, Vite proxies /api → localhost:8000 via vite.config.js
const BASE = import.meta.env.VITE_API_URL
  ? import.meta.env.VITE_API_URL + '/api'
  : '/api'

const api = axios.create({ baseURL: BASE })

export const predict         = (ticker)               => api.get(`/predict/${ticker}`)
export const predictBatch    = (tickers)              => api.get(`/predict/batch?tickers=${tickers.join(',')}`)
export const getLiveQuote    = (ticker)               => api.get(`/quote/${ticker}`)
export const getOHLCV        = (ticker, period = 1)   => api.get(`/stocks/ohlcv/${ticker}?period=${period}`)
export const getStockInfo    = (ticker)               => api.get(`/stocks/info/${ticker}`)
export const searchStock     = (q)                    => api.get(`/stocks/search?q=${q}`)
export const getSuggestions  = (q)                    => api.get(`/stocks/suggestions?q=${q}`)
export const trainModel      = (ticker, force=false)  => api.post('/train', { ticker, force_retrain: force })
export const getTrainStatus  = (ticker)               => api.get(`/train/status/${ticker}`)
export const runBacktest     = (ticker, period = 2)   => api.get(`/backtest/${ticker}?period=${period}`)
export const getHistory      = (ticker, limit = 30)   => api.get(`/history/${ticker}?limit=${limit}`)
export const getWatchlist    = ()                     => api.get('/watchlist')
export const addWatchlist    = (ticker, name = '')    => api.post('/watchlist', { ticker, name })
export const removeWatchlist = (ticker)               => api.delete(`/watchlist/${ticker}`)
export const getDefaultList  = ()                     => api.get('/stocks/default')
// alias
export const getDefaultWatchlist = getDefaultList
