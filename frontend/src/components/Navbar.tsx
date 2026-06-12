import { Link, useLocation } from 'react-router-dom'
import { clsx } from 'clsx'

const LINKS = [
  { to: '/', label: 'Predictions' },
  { to: '/about', label: 'How It Works' },
]

export function Navbar() {
  const { pathname } = useLocation()

  return (
    <nav className="sticky top-0 z-50 border-b border-white/[0.06] bg-navy-900/80 backdrop-blur-md">
      <div className="max-w-6xl mx-auto px-4 h-14 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 font-black text-lg tracking-tight">
          <span className="text-2xl">⚽</span>
          <span className="text-white">FIFA</span>
          <span className="text-indigo-400">Predictor</span>
          <span className="pill bg-amber-500/10 text-amber-400 border border-amber-500/20 text-[10px] ml-1">2026</span>
        </Link>

        <div className="flex items-center gap-1">
          {LINKS.map(l => (
            <Link
              key={l.to}
              to={l.to}
              className={clsx(
                'px-3 py-1.5 rounded-lg text-sm font-medium transition-colors',
                pathname === l.to
                  ? 'bg-indigo-500/10 text-indigo-300'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-white/[0.04]'
              )}
            >
              {l.label}
            </Link>
          ))}
        </div>
      </div>
    </nav>
  )
}
