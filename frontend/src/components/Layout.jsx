import { Outlet, NavLink } from 'react-router-dom'
import { TrendingUp, Search, BarChart2, Bookmark, HelpCircle } from 'lucide-react'

const nav = [
  { to: '/',             label: 'Dashboard',    icon: TrendingUp },
  { to: '/predict',      label: 'Predict',      icon: Search },
  { to: '/backtest',     label: 'Backtest',     icon: BarChart2 },
  { to: '/watchlist',    label: 'Watchlist',    icon: Bookmark },
  { to: '/how-it-works', label: 'How It Works', icon: HelpCircle },
]

export default function Layout() {
  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="hidden md:flex flex-col w-56 bg-gray-900 border-r border-gray-800 p-4 gap-1 fixed h-full z-10">
        {/* Logo */}
        <div className="mb-6 flex items-center gap-2 px-2 pt-2">
          <div className="w-8 h-8 bg-brand-600 rounded-lg flex items-center justify-center">
            <TrendingUp size={18} className="text-white" />
          </div>
          <div>
            <div className="font-bold text-white text-sm leading-tight">StockSage</div>
            <div className="text-xs text-gray-400">AI Trading Signals</div>
          </div>
        </div>

        {nav.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors
              ${isActive
                ? 'bg-brand-600/20 text-brand-400 border border-brand-600/30'
                : 'text-gray-400 hover:text-white hover:bg-gray-800'
              }`
            }
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}

        {/* Footer */}
        <div className="mt-auto px-2 text-xs text-gray-600 leading-relaxed">
          <p>Multi-Agent Meta-Ensemble Framework</p>
          <p className="mt-1">Not financial advice.</p>
        </div>
      </aside>

      {/* Mobile header */}
      <header className="md:hidden fixed top-0 left-0 right-0 bg-gray-900 border-b border-gray-800 z-10 flex items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 bg-brand-600 rounded-lg flex items-center justify-center">
            <TrendingUp size={14} className="text-white" />
          </div>
          <span className="font-bold text-white">StockSage AI</span>
        </div>
      </header>

      {/* Mobile bottom nav */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-gray-900 border-t border-gray-800 z-10 flex justify-around py-2">
        {nav.slice(0, 4).map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex flex-col items-center gap-0.5 px-3 py-1 text-xs
              ${isActive ? 'text-brand-400' : 'text-gray-500'}`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Main content */}
      <main className="flex-1 md:ml-56 pt-14 md:pt-0 pb-20 md:pb-0 overflow-auto">
        <div className="max-w-6xl mx-auto p-4 md:p-6">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
