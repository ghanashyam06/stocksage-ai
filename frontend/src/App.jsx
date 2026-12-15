import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Predict from './pages/Predict'
import Backtest from './pages/Backtest'
import Watchlist from './pages/Watchlist'
import HowItWorks from './pages/HowItWorks'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="predict" element={<Predict />} />
        <Route path="predict/:ticker" element={<Predict />} />
        <Route path="backtest" element={<Backtest />} />
        <Route path="watchlist" element={<Watchlist />} />
        <Route path="how-it-works" element={<HowItWorks />} />
      </Route>
    </Routes>
  )
}
