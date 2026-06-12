import { useMemo, useState } from 'react'
import { usePredictions } from '../hooks/usePredictions'
import { MatchCard } from '../components/MatchCard'
import { type Prediction } from '../utils/api'

const COMPETITIONS = [
  'All',
  'FIFA World Cup',
  'UEFA Euro',
  'Copa America',
  'UEFA Nations League',
  'FIFA Club World Cup',
]

function Skeleton() {
  return (
    <div className="card-glass animate-pulse">
      <div className="p-4 border-b border-white/[0.06]">
        <div className="h-4 bg-white/[0.06] rounded w-1/3" />
      </div>
      <div className="p-4 flex gap-4">
        <div className="h-10 w-14 bg-white/[0.06] rounded" />
        <div className="flex-1 space-y-2">
          <div className="h-3 bg-white/[0.06] rounded w-2/3" />
          <div className="h-3 bg-white/[0.06] rounded w-1/2" />
        </div>
        <div className="h-10 w-14 bg-white/[0.06] rounded" />
      </div>
      <div className="px-4 pb-4 space-y-2">
        <div className="h-2 bg-white/[0.06] rounded" />
        <div className="h-3 bg-white/[0.06] rounded w-1/4" />
      </div>
    </div>
  )
}

export function Dashboard() {
  const [activeComp, setActiveComp] = useState('All')
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState<'date' | 'confidence'>('date')

  const params = useMemo(() => ({
    competition: activeComp !== 'All' ? activeComp : undefined,
    team: search || undefined,
    limit: 100,
  }), [activeComp, search])

  const { data, total, loading, error } = usePredictions(params)

  const sorted = useMemo(() => {
    if (sort === 'confidence') {
      return [...data].sort((a, b) =>
        Math.max(b.prob_home_win, b.prob_away_win) - Math.max(a.prob_home_win, a.prob_away_win)
      )
    }
    return [...data].sort((a, b) => a.date.localeCompare(b.date))
  }, [data, sort])

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      {/* Page header */}
      <div className="mb-8">
        <h1 className="text-3xl font-black text-white mb-1">
          World Cup 2026 <span className="text-indigo-400">Predictions</span>
        </h1>
        <p className="text-slate-400 text-sm">
          Ensemble model: XGBoost · Poisson · Market odds
          {total > 0 && <span className="ml-2 text-slate-600">· {total} upcoming matches</span>}
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-6">
        {/* Competition pills */}
        <div className="flex flex-wrap gap-1.5">
          {COMPETITIONS.map(c => (
            <button
              key={c}
              onClick={() => setActiveComp(c)}
              className={`pill border transition-colors text-xs ${
                activeComp === c
                  ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40'
                  : 'bg-white/[0.03] text-slate-400 border-white/[0.08] hover:border-white/20'
              }`}
            >
              {c}
            </button>
          ))}
        </div>

        {/* Search */}
        <input
          type="text"
          placeholder="Search team..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="ml-auto bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-1.5 text-sm text-slate-300 placeholder-slate-600 focus:outline-none focus:border-indigo-500/50 w-44"
        />

        {/* Sort */}
        <select
          value={sort}
          onChange={e => setSort(e.target.value as 'date' | 'confidence')}
          className="bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-1.5 text-sm text-slate-300 focus:outline-none"
        >
          <option value="date">Sort: Date</option>
          <option value="confidence">Sort: Confidence</option>
        </select>
      </div>

      {/* Error */}
      {error && (
        <div className="card-glass border-red-500/20 p-4 text-red-400 text-sm mb-6">
          Failed to load predictions: {error}
        </div>
      )}

      {/* Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {loading
          ? Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} />)
          : sorted.length === 0
            ? (
              <div className="col-span-full text-center py-16 text-slate-500">
                <div className="text-4xl mb-3">⚽</div>
                <p>No predictions available yet.</p>
                <p className="text-sm mt-1">Run the pipeline to generate predictions.</p>
              </div>
            )
            : sorted.map((p: Prediction) => <MatchCard key={p.fixture_id} prediction={p} />)
        }
      </div>
    </div>
  )
}
