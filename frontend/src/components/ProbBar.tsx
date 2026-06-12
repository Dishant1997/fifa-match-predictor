import { type Prediction } from '../utils/api'

interface Props {
  prediction: Prediction
  size?: 'sm' | 'lg'
}

export function ProbBar({ prediction, size = 'sm' }: Props) {
  const hp = Math.round(prediction.prob_home_win * 100)
  const dp = Math.round(prediction.prob_draw * 100)
  const ap = 100 - hp - dp

  const pctText = size === 'lg' ? 'text-3xl font-black' : 'text-xl font-bold'
  const barH    = size === 'lg' ? 'h-3' : 'h-2'

  return (
    <div>
      {/* Segmented bar */}
      <div className={`flex gap-0.5 ${barH} rounded-full overflow-hidden mb-3`}>
        <div
          className="bg-gradient-to-r from-indigo-600 to-indigo-400 rounded-l-full transition-all"
          style={{ width: `${hp}%` }}
        />
        <div className="bg-slate-600" style={{ width: `${dp}%` }} />
        <div
          className="bg-gradient-to-r from-pink-500 to-pink-400 rounded-r-full transition-all"
          style={{ width: `${ap}%` }}
        />
      </div>

      {/* Labels */}
      <div className="flex justify-between text-center">
        <div>
          <div className={`${pctText} text-indigo-400`}>{hp}%</div>
          <div className="text-[10px] text-slate-500 uppercase tracking-wider mt-0.5">Home Win</div>
        </div>
        <div>
          <div className={`${pctText} text-slate-500`}>{dp}%</div>
          <div className="text-[10px] text-slate-500 uppercase tracking-wider mt-0.5">Draw</div>
        </div>
        <div>
          <div className={`${pctText} text-pink-400`}>{ap}%</div>
          <div className="text-[10px] text-slate-500 uppercase tracking-wider mt-0.5">Away Win</div>
        </div>
      </div>
    </div>
  )
}
