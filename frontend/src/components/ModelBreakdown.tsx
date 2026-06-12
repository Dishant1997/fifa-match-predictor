import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { type Prediction } from '../utils/api'

interface Props { prediction: Prediction }

export function ModelBreakdown({ prediction: p }: Props) {
  if (!p.xgb_home && !p.poisson_home) return null

  const models = [
    { name: 'XGBoost', home: p.xgb_home ?? 0, draw: p.xgb_draw ?? 0, away: p.xgb_away ?? 0 },
    { name: 'Poisson',  home: p.poisson_home ?? 0, draw: p.poisson_draw ?? 0, away: p.poisson_away ?? 0 },
    { name: 'Ensemble', home: p.prob_home_win, draw: p.prob_draw, away: p.prob_away_win },
  ]

  const chartData = models.map(m => ({
    name: m.name,
    Home: Math.round(m.home * 100),
    Draw: Math.round(m.draw * 100),
    Away: Math.round(m.away * 100),
  }))

  return (
    <div className="card-glass p-5">
      <h3 className="text-sm font-semibold text-slate-300 mb-4">Model Breakdown</h3>
      <ResponsiveContainer width="100%" height={160}>
        <BarChart data={chartData} barCategoryGap="30%">
          <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} domain={[0, 100]} unit="%" />
          <Tooltip
            contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
            labelStyle={{ color: '#f1f5f9', fontWeight: 600 }}
            itemStyle={{ color: '#94a3b8' }}
            formatter={(val: number) => `${val}%`}
          />
          <Bar dataKey="Home" fill="#6366f1" radius={[3, 3, 0, 0]} />
          <Bar dataKey="Draw"  fill="#475569" radius={[3, 3, 0, 0]} />
          <Bar dataKey="Away"  fill="#ec4899" radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
      <div className="flex gap-4 mt-2 justify-center">
        {[['Home Win','#6366f1'],['Draw','#475569'],['Away Win','#ec4899']].map(([label, color]) => (
          <span key={label} className="flex items-center gap-1.5 text-xs text-slate-400">
            <span className="w-2.5 h-2.5 rounded-sm" style={{ background: color }} />
            {label}
          </span>
        ))}
      </div>
    </div>
  )
}
