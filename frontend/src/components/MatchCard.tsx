import { Link } from 'react-router-dom'
import { type Prediction } from '../utils/api'
import { ProbBar } from './ProbBar'
import { format, parseISO } from 'date-fns'

interface Props {
  prediction: Prediction
}

const FLAG_BASE = 'https://flagcdn.com/w80'

const TEAM_ISO: Record<string, string> = {
  Brazil: 'br', Argentina: 'ar', France: 'fr', England: 'gb-eng',
  Germany: 'de', Spain: 'es', Portugal: 'pt', Italy: 'it',
  Netherlands: 'nl', Uruguay: 'uy', Croatia: 'hr', Morocco: 'ma',
  Japan: 'jp', 'South Korea': 'kr', USA: 'us', Mexico: 'mx',
  Australia: 'au', Senegal: 'sn', Switzerland: 'ch', Belgium: 'be',
  Poland: 'pl', Denmark: 'dk', Serbia: 'rs', Ecuador: 'ec',
  Cameroon: 'cm', Ghana: 'gh', Canada: 'ca', Qatar: 'qa',
  Colombia: 'co', Chile: 'cl',
}

function flagUrl(team: string) {
  const iso = TEAM_ISO[team]
  return iso ? `${FLAG_BASE}/${iso}.png` : null
}

function competitionColor(comp: string) {
  if (comp.includes('World Cup')) return 'bg-amber-500/10 text-amber-400 border-amber-500/20'
  if (comp.includes('Euro'))      return 'bg-blue-500/10 text-blue-400 border-blue-500/20'
  if (comp.includes('Copa'))      return 'bg-green-500/10 text-green-400 border-green-500/20'
  return 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20'
}

export function MatchCard({ prediction: p }: Props) {
  const dateStr = (() => {
    try { return format(parseISO(p.date.replace(' ', 'T')), 'MMM d, yyyy') }
    catch { return p.date.slice(0, 10) }
  })()

  const homeFav = p.prob_home_win > p.prob_away_win && p.prob_home_win > p.prob_draw
  const awayFav = p.prob_away_win > p.prob_home_win && p.prob_away_win > p.prob_draw

  return (
    <Link
      to={`/match/${p.fixture_id}`}
      className="block card-glass hover:border-indigo-500/30 hover:bg-white/[0.05] transition-all duration-200 animate-fade-in group"
    >
      {/* Header */}
      <div className="flex items-center justify-between p-4 pb-3 border-b border-white/[0.06]">
        <span className={`pill border ${competitionColor(p.competition)}`}>
          {p.competition}
        </span>
        <span className="text-xs text-slate-500">{dateStr}</span>
      </div>

      {/* Matchup */}
      <div className="flex items-center justify-between px-4 py-4 gap-3">
        {/* Home */}
        <div className={`flex flex-col items-center gap-2 flex-1 ${homeFav ? 'opacity-100' : 'opacity-75'}`}>
          {flagUrl(p.home_team)
            ? <img src={flagUrl(p.home_team)!} alt={p.home_team} className="w-14 h-10 object-cover rounded-md shadow-lg" />
            : <div className="w-14 h-10 bg-slate-700 rounded-md" />
          }
          <span className="text-sm font-bold text-center leading-tight">{p.home_team}</span>
          {homeFav && <span className="text-[9px] text-amber-400 font-semibold uppercase tracking-wider">Favourite</span>}
        </div>

        {/* VS / Score */}
        <div className="flex flex-col items-center gap-1 shrink-0">
          <div className="text-2xl font-black text-slate-200 tracking-tight">{p.predicted_score}</div>
          <div className="text-[10px] text-slate-600 uppercase tracking-wider">predicted</div>
          <div className="text-xs text-slate-500 mt-1">xG {p.xg_home} – {p.xg_away}</div>
        </div>

        {/* Away */}
        <div className={`flex flex-col items-center gap-2 flex-1 ${awayFav ? 'opacity-100' : 'opacity-75'}`}>
          {flagUrl(p.away_team)
            ? <img src={flagUrl(p.away_team)!} alt={p.away_team} className="w-14 h-10 object-cover rounded-md shadow-lg" />
            : <div className="w-14 h-10 bg-slate-700 rounded-md" />
          }
          <span className="text-sm font-bold text-center leading-tight">{p.away_team}</span>
          {awayFav && <span className="text-[9px] text-amber-400 font-semibold uppercase tracking-wider">Favourite</span>}
        </div>
      </div>

      {/* Probability bar */}
      <div className="px-4 pb-4">
        <ProbBar prediction={p} />
      </div>

      {/* Narrative */}
      {p.narrative && (
        <div className="px-4 pb-4 pt-0">
          <p className="text-xs text-slate-400 italic leading-relaxed border-l-2 border-indigo-500/40 pl-3">
            {p.narrative}
          </p>
        </div>
      )}

      {/* Card image link */}
      {p.card_url && (
        <div className="px-4 pb-4">
          <a
            href={p.card_url}
            target="_blank"
            rel="noreferrer"
            onClick={e => e.stopPropagation()}
            className="text-[11px] text-indigo-400 hover:text-indigo-300 underline underline-offset-2"
          >
            View shareable card →
          </a>
        </div>
      )}
    </Link>
  )
}
