export interface Prediction {
  fixture_id: number
  competition: string
  date: string
  home_team: string
  away_team: string
  prob_home_win: number
  prob_draw: number
  prob_away_win: number
  predicted_score: string
  xg_home: number
  xg_away: number
  narrative: string
  xgb_home?: number
  xgb_draw?: number
  xgb_away?: number
  poisson_home?: number
  poisson_draw?: number
  poisson_away?: number
  elo_home?: number
  elo_away?: number
  h2h_win_rate?: number
  home_form_points?: number
  away_form_points?: number
  card_url?: string
}

export interface PredictionListResponse {
  total: number
  predictions: Prediction[]
}

const BASE = '/api/v1'

async function apiFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`API ${res.status}: ${res.statusText}`)
  return res.json() as Promise<T>
}

export const api = {
  predictions: (params?: { competition?: string; team?: string; limit?: number; offset?: number }) => {
    const qs = new URLSearchParams()
    if (params?.competition) qs.set('competition', params.competition)
    if (params?.team) qs.set('team', params.team)
    if (params?.limit)  qs.set('limit',  String(params.limit))
    if (params?.offset) qs.set('offset', String(params.offset))
    return apiFetch<PredictionListResponse>(`/predictions?${qs}`)
  },
  prediction: (id: number) => apiFetch<Prediction>(`/predictions/${id}`),
  health: () => apiFetch<{ status: string; model_loaded: boolean; predictions_available: number }>('/health'),
}
