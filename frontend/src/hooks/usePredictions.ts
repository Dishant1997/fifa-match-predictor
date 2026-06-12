import { useEffect, useState } from 'react'
import { api, type Prediction, type PredictionListResponse } from '../utils/api'

interface State {
  data: Prediction[]
  total: number
  loading: boolean
  error: string | null
}

export function usePredictions(params?: {
  competition?: string
  team?: string
  limit?: number
  offset?: number
}) {
  const [state, setState] = useState<State>({ data: [], total: 0, loading: true, error: null })

  useEffect(() => {
    let cancelled = false
    setState(s => ({ ...s, loading: true, error: null }))
    api.predictions(params)
      .then((res: PredictionListResponse) => {
        if (!cancelled) setState({ data: res.predictions, total: res.total, loading: false, error: null })
      })
      .catch((err: Error) => {
        if (!cancelled) setState(s => ({ ...s, loading: false, error: err.message }))
      })
    return () => { cancelled = true }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params?.competition, params?.team, params?.limit, params?.offset])

  return state
}

export function usePrediction(id: number) {
  const [state, setState] = useState<{ data: Prediction | null; loading: boolean; error: string | null }>({
    data: null, loading: true, error: null,
  })
  useEffect(() => {
    let cancelled = false
    api.prediction(id)
      .then(d => { if (!cancelled) setState({ data: d, loading: false, error: null }) })
      .catch((e: Error) => { if (!cancelled) setState({ data: null, loading: false, error: e.message }) })
    return () => { cancelled = true }
  }, [id])
  return state
}
