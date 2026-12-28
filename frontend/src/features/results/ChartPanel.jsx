import { lazy, Suspense } from 'react'
import { categoryForStage, CATEGORIES, isStageScale } from '../../shared/categories.js'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import CategoryLabel from './CategoryLabel.jsx'
import ChartBoundary from './ChartBoundary.jsx'
import DataTable from './DataTable.jsx'
import StatCard from './StatCard.jsx'
import { summarise } from './chartSpec.js'

const PlotlyChart = lazy(() => import('./PlotlyChart.jsx'))

const DRAWN = ['bar', 'hbar', 'line', 'profile']

function tableProps(chart) {
  if (chart.kind === 'profile') {
    const [series] = chart.series
    return {
      rowHeader: chart.yLabel,
      rows: series.y,
      columns: [{ header: chart.xLabel, values: chart.x }],
    }
  }
  return {
    rowHeader: chart.xLabel,
    rows: chart.x,
    columns: chart.series.map((series) => ({ header: series.name, values: series.y })),
  }
}

function Legend({ chart }) {
  const present = new Set(chart.series[0].y.map(categoryForStage))
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
      {CATEGORIES.filter((category) => present.has(category.key)).map((category) => (
        <li key={category.key}>
          <CategoryLabel category={category.key} />
        </li>
      ))}
    </ul>
  )
}

export default function ChartPanel({ chart }) {
  const { lang, t } = useI18n()

  if (chart.kind === 'stat') return <StatCard chart={chart} />

  // Table answers, and kinds not drawn yet (stacked), are shown as a table.
  if (!DRAWN.includes(chart.kind)) {
    const props = tableProps(chart)
    const table = <DataTable caption={t('summaryTable', { n: props.rows.length })} {...props} />
    if (!chart.yLabel) return table
    // The column heads are places or sectors, so the metric and unit are said here.
    return (
      <figure className="m-0 space-y-2">
        <figcaption className="font-semibold">{chart.yLabel}</figcaption>
        {table}
      </figure>
    )
  }

  const summary = summarise(chart, t)
  const drawn = chart.series.filter((series) => !series.tableOnly)
  const values = <DataTable caption={summary} {...tableProps(chart)} />

  return (
    <figure className="m-0 space-y-3">
      {chart.kind === 'line' && chart.yLabel && <p className="font-semibold">{chart.yLabel}</p>}
      <ChartBoundary
        fallback={
          <div className="space-y-2">
            <p lang={lang}>{t('chartFailed')}</p>
            {values}
          </div>
        }
      >
        <div className="neatline">
          {/* The picture is hidden from screen readers; the caption and table carry it. */}
          <div aria-hidden="true">
            <Suspense
              fallback={
                <div lang={lang} className="flex h-72 flex-col justify-end gap-2">
                  <div className="skeleton h-1/2 w-full" />
                  <p className="text-sm text-ink-soft">{t('chartLoading')}</p>
                </div>
              }
            >
              <PlotlyChart chart={chart} />
            </Suspense>
          </div>
        </div>
        {chart.series.length === 1 && isStageScale(chart.thresholds) && <Legend chart={chart} />}
        {drawn.length > 1 && (
          <p className="text-sm">{drawn.map((series) => series.name).join(', ')}</p>
        )}
        <figcaption lang={lang} className="text-sm text-ink-soft">
          {summary}
        </figcaption>
        <details>
          <summary lang={lang} className="min-h-11 py-2.5 text-deep">
            {t('showValues')}
          </summary>
          {values}
        </details>
      </ChartBoundary>
    </figure>
  )
}
