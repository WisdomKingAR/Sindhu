// Builds the CSV behind "Download CSV": the rows and labels on screen, then sources and warnings.
import { categoryForStage, findCategory, isStageScale } from '../../shared/categories.js'
import { httpsUrl } from '../../shared/format.js'

// Numbers go in as they are. Text is quoted, and a leading ' stops a spreadsheet running it.
function field(value) {
  if (value === null || value === undefined) return ''
  if (typeof value === 'number') return String(value)
  const text = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value
  return `"${text.replaceAll('"', '""')}"`
}

// The same layouts as StatCard and tableProps in ChartPanel.
function chartRows(chart, t) {
  const [first] = chart.series
  const cell = (value) => (findCategory(value) ? t(value) : value)

  if (chart.kind === 'stat') {
    const staged = isStageScale(chart.thresholds)
    return [
      [t('item'), chart.yLabel || first.name, ...(staged ? [t('keyTitle')] : [])],
      ...first.y.map((value, index) => [
        chart.x[index],
        value,
        ...(staged ? [value === null ? null : t(categoryForStage(value))] : []),
      ]),
    ]
  }
  if (chart.kind === 'profile') {
    return [
      [chart.yLabel || t('item'), chart.xLabel],
      ...first.y.map((depth, index) => [depth, chart.x[index]]),
    ]
  }
  return [
    // The metric and unit, which the column heads do not always say.
    ...(chart.yLabel ? [[chart.yLabel]] : []),
    [chart.xLabel || t('item'), ...chart.series.map((series) => series.name)],
    ...chart.x.map((label, row) => [label, ...chart.series.map((series) => cell(series.y[row]))]),
  ]
}

export function toCsv({ chart, sources, warnings }, t) {
  const rows = chartRows(chart, t)
  if (sources.length > 0) {
    rows.push(
      [],
      [t('sources'), t('period'), t('csvLink')],
      ...sources.map((source) => [source.title, source.period, httpsUrl(source.url) ?? t('unsafeLink')]),
    )
  }
  if (warnings.length > 0) rows.push([], [t('warnings')], ...warnings.map((warning) => [warning]))
  // The BOM tells Excel the file is UTF-8.
  return `\uFEFF${rows.map((row) => row.map(field).join(',')).join('\r\n')}\r\n`
}

export function downloadCsv(response, t) {
  const url = URL.createObjectURL(new Blob([toCsv(response, t)], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'sindhu-data.csv'
  link.click()
  URL.revokeObjectURL(url)
}
