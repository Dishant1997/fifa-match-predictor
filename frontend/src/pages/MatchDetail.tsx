import { useParams, Link } from 'react-router-dom'
import { usePrediction } from '../hooks/usePredictions'
import { ProbBar } from '../components/ProbBar'
import { ModelBreakdown } from '../components/ModelBreakdown'
import { format, parseISO } from 'date-fns'

const TEAM_ISO: Record<string, string> = {
  Brazil: 'br', Argentina: 'ar', France: 'fr', England: 'gb-eng',
  Germany: 'de', Spain: 'es', Portugal: 'pt', Italy: 'it',
  Netherlands: 'nl', Uruguay: 'uy', Croatia: 'hr', Morocco: 'ma',
  Japan: 'jp', 'South Korea': 'kr', USA: 'us', Mexico: 'mx',
  Australia: 'au', Senegal: 'sn', Switzerland: 'ch', Belgium: 'be',
}

function StatCell({ label, value, accent }: { label: string; value: string | number; accent?: boolean }) {
  return (
    <div className="flex flex-col items-center p-3">
      <div className={`text-lg font-bold ${accent ? 'text-emerald-400' : 'text-slate-200'}`}>{value}</div>
      <div className="text-[10px] text-slate-500 uppercase tracking-wider mt-0.5">{label}</div>
    </div>
  )
}

export function MatchDetail() {
  const { id } = useParams<{ id: string }>()
  const { data: p, loading, error } = usePrediction(Number(id))

  if (loading) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-12 animate-pulse space-y-4">
        <div className="h-8 bg-white/[0.06] rounded w-2/3" />
        <div className="h-48 bg-white/[0.06] rounded-2xl" />
        <div className="h-32 bg-white/[0.06] rounded-2xl" />
      </div>
    )
  }

  if (error || !p) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-12 text-center">
        <p className="text-red-400 mb-4">{error ?? 'Match not found'}</p>
        <Link to="/" className="text-indigo-400 hover:underline">← Back to predictions</Link>
      </div>
    )
  }

  const dateStr = (() => {
    try { return format(parseISO(p.date.replace(' ', 'T')), 'EEEE, MMMM d yyyy') }
    catch { return p.date.slice(0, 10) }
  })()

  const homeIso = TEAM_ISO[p.home_team]
  const awayIso = TEAM_ISO[p.away_team]

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-5 animate-slide-up">
      <Link to="/" className="text-sm text-slate-500 hover:text-slate-300 flex items-center gap-1">
        ← Back
      </Link>

      {/* Header card */}
      <div className="card-glass p-6">
        <div className="flex items-center justify-between mb-6">
          <span className="pill bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 text-xs">{p.competition}</span>
          <span className="text-sm text-slate-500">{dateStr}</span>
        </div>

        {/* Teams */}
        <div className="flex items-center justify-between gap-4 mb-8">
          <div className="flex flex-col items-center gap-3 flex-1">
            {homeIso
              ? <img src={`https://flagcdn.com/w80/${homeIso}.png`} alt={p.home_team} className="w-20 h-14 object-cover rounded-lg shadow-lg" />
              : <div className="w-20 h-14 bg-slate-700 rounded-lg" />
            }
            <div className="text-xl font-black text-center">{p.home_team}</div>
            {p.elo_home && <div className="text-xs text-slate-500">ELO {Math.round(p.elo_home)}</div>}
          </div>

          <div className="flex flex-col items-center gap-2 shrink-0">
            <div className="text-4xl font-black text-white tracking-tight">{p.predicted_score}</div>
            <div className="text-xs text-slate-600 uppercase tracking-wider">Predicted Score</div>
          </div>

          <div className="flex flex-col items-center gap-3 flex-1">
            {awayIso
              ? <img src={`https://flagcdn.com/w80/${awayIso}.png`} alt={p.away_team} className="w-20 h-14 object-cover rounded-lg shadow-lg" />
              : <div className="w-20 h-14 bg-slate-700 rounded-lg" />
            }
            <div className="text-xl font-black text-center">{p.away_team}</div>
            {p.elo_away && <div className="text-xs text-slate-500">ELO {Math.round(p.elo_away)}</div>}
          </div>
        </div>

        <ProbBar prediction={p} size="lg" />
      </div>

      {/* Stats strip */}
      <div className="card-glass grid grid-cols-3 sm:grid-cols-6 divide-x divide-white/[0.06]">
        <StatCell label="xG Home" value={p.xg_home} accent />
        <StatCell label="xG Away" value={p.xg_away} accent />
        <StatCell label="H2H Win %" value={`${Math.round((p.h2h_win_rate ?? 0.33) * 100)}%`} />
        <StatCell label="ELO Diff" value={p.elo_home && p.elo_away ? `${Math.round(p.elo_home - p.elo_away) >= 0 ? '+' : ''}${Math.round(p.elo_home - p.elo_away)}` : '—'} />
        <StatCell label="Home Form" value={p.home_form_points ?? '—'} />
        <StatCell label="Away Form" value={p.away_form_points ?? '—'} />
      </div>

      {/* Narrative */}
      <div className="card-glass p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-3">AI Analysis</h3>
        <p className="text-sm text-slate-300 italic leading-relaxed border-l-2 border-indigo-500/50 pl-3">
          {p.narrative}
        </p>
      </div>

      {/* Model breakdown chart */}
      <ModelBreakdown prediction={p} />

      {/* Shareable card */}
      {p.card_url && (
        <div className="card-glass p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">Shareable Card</h3>
          <a href={p.card_url} target="_blank" rel="noreferrer">
            <img
              src={p.card_url}
              alt={`${p.home_team} vs ${p.away_team}`}
              className="w-full rounded-lg shadow-xl hover:opacity-90 transition-opacity"
            />
          </a>
          <p className="text-xs text-slate-500 mt-2 text-center">Click to open full resolution</p>
        </div>
      )}

      <p className="text-xs text-slate-600 text-center pb-4">
        Predictions are probabilistic, not guaranteed. For informational purposes only.
      </p>
    </div>
  )
}
