import { categoryForStage, isStageScale } from '../../shared/categories.js'
import { formatNumber } from '../../shared/format.js'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import CategoryLabel from './CategoryLabel.jsx'

// A sounding scale: where the value falls between the 70, 90 and 100% lines.
function StageScale({ value }) {
  const top = Math.max(150, Math.ceil(value / 10) * 10)
  const at = (point) => `${(point / top) * 100}%`
  const bands = [
    ['bg-safe', 0, 70],
    ['bg-semi', 70, 90],
    ['bg-critical', 90, 100],
    ['bg-over', 100, top],
  ]
  return (
    <div aria-hidden="true" className="relative mt-5 mr-3 pb-6">
      <div className="relative h-3">
        {bands.map(([swatch, from, to]) => (
          <span key={swatch} className={`absolute inset-y-0 ${swatch}`} style={{ left: at(from), width: at(to - from) }} />
        ))}
        <span className="absolute -top-2 -bottom-2 -ml-0.5 w-1 bg-ink" style={{ left: at(Math.max(0, value)) }} />
      </div>
      {[0, 70, 90, 100].map((point) => (
        <span
          key={point}
          className={`absolute bottom-0 text-xs text-ink-soft tabular-nums ${point === 0 ? '' : '-translate-x-1/2'}`}
          style={{ left: at(point) }}
        >
          {point}
        </span>
      ))}
    </div>
  )
}

export default function StatCard({ chart }) {
  const { lang, t } = useI18n()
  const [series] = chart.series
  const staged = isStageScale(chart.thresholds)

  return (
    <div className="space-y-6">
      {series.y.map((value, index) => (
        <div key={index} className="neatline">
          <p className="text-ink-soft">{chart.x[index]}</p>
          <p className="font-head text-5xl font-semibold text-deep tabular-nums">
            {value === null ? <span lang={lang}>{t('not_computed')}</span> : formatNumber(value)}
          </p>
          <p className="text-sm">{chart.yLabel || series.name}</p>
          {/* No value, no category here: the answer text says why (saline or not given). */}
          {staged && value !== null && (
            <p className="mt-2 text-lg font-semibold">
              <CategoryLabel category={categoryForStage(value)} />
            </p>
          )}
          {staged && value !== null && <StageScale value={value} />}
        </div>
      ))}
    </div>
  )
}
