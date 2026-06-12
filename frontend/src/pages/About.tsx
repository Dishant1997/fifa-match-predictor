export function About() {
  const steps = [
    { icon: '📡', title: 'Data Ingestion', desc: 'Live fixtures, odds, and historical results from API-Football. Updated daily via scheduler.' },
    { icon: '⚡', title: 'Feature Engineering', desc: 'ELO ratings, form (last 5), H2H stats, implied odds probabilities, days rest, xG proxies.' },
    { icon: '🤖', title: 'XGBoost Classifier', desc: '500-tree gradient boosted model trained on 3+ years of international football results (50% ensemble weight).' },
    { icon: '📐', title: 'Poisson Model', desc: 'Dixon-Coles Poisson model computes score probability matrix from attack/defence form (25% weight).' },
    { icon: '📊', title: 'Market Odds', desc: 'Vig-adjusted implied probabilities from Bet365 via API-Football encode market wisdom (25% weight).' },
    { icon: '✍️', title: 'AI Narrative', desc: 'Claude claude-sonnet-4-6 writes a punchy 2-sentence match preview from the prediction output.' },
    { icon: '🎨', title: 'Match Cards', desc: '1200×630 PNG match cards rendered via Playwright — optimised for LinkedIn and Twitter sharing.' },
  ]

  return (
    <div className="max-w-3xl mx-auto px-4 py-10">
      <h1 className="text-3xl font-black text-white mb-2">How It Works</h1>
      <p className="text-slate-400 mb-10 text-sm">
        A full ML pipeline built for FIFA World Cup 2026 predictions.
      </p>

      <div className="space-y-3">
        {steps.map((s, i) => (
          <div key={i} className="card-glass flex gap-4 p-5">
            <div className="text-2xl shrink-0 mt-0.5">{s.icon}</div>
            <div>
              <h3 className="font-semibold text-slate-200 mb-1">{s.title}</h3>
              <p className="text-sm text-slate-400 leading-relaxed">{s.desc}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="card-glass p-5 mt-6">
        <h3 className="font-semibold text-slate-200 mb-3">Model Architecture</h3>
        <pre className="text-xs text-slate-400 font-mono leading-loose whitespace-pre-wrap">
{`Features ──► XGBoost Classifier ──── (50%)
         ──► Poisson Model     ──── (25%)  ──► Ensemble → {win%, draw%, loss%}
         ──► Market Odds       ──── (25%)`}
        </pre>
      </div>

      <p className="text-xs text-slate-600 text-center mt-8">
        Predictions are probabilistic, not guaranteed. For informational purposes only.
      </p>
    </div>
  )
}
