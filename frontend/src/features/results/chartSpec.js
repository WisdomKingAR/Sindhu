// Turns a contract chart into what Plotly draws. No React here, so it can be tested.
import { categoryForStage, findCategory, isStageScale } from '../../shared/categories.js'
import { formatNumber } from '../../shared/format.js'

// Plotly reads a little HTML in labels (<a>, <br>), and these strings come from outside.
export const plain = (value) =>
  String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')

export function readTheme() {
  const style = getComputedStyle(document.documentElement)
  return (name) => style.getPropertyValue(name).trim() || undefined
}

function baseLayout(color) {
  return {
    autosize: true,
    paper_bgcolor: color('--color-sheet'),
    plot_bgcolor: color('--color-sheet'),
    font: { family: color('--font-body'), size: 13, color: color('--color-ink') },
    dragmode: false,
    showlegend: false,
    hovermode: 'closest',
  }
}

const axis = (title, color) => ({
  title: { text: plain(title), standoff: 10 },
  automargin: true,
  fixedrange: true,
  gridcolor: color('--color-line'),
  linecolor: color('--color-edge'),
  zeroline: false,
})

function barSpec(chart, color) {
  const sideways = chart.kind === 'hbar'
  // Positions, not names, so that two places with the same name stay two bars.
  const positions = chart.x.map((_, index) => index)
  const byCategory = chart.series.length === 1 && isStageScale(chart.thresholds)
  const seriesColors = ['--color-deep', '--color-edge', '--color-ink', '--color-ink-soft']

  const data = chart.series.map((series, index) => {
    const marker = byCategory
      ? series.y.map((v) => color(findCategory(categoryForStage(v))?.colorVar ?? '--color-saline'))
      : color(seriesColors[index % seriesColors.length])
    return {
      type: 'bar',
      name: plain(series.name),
      orientation: sideways ? 'h' : 'v',
      x: sideways ? series.y : positions,
      y: sideways ? positions : series.y,
      marker: { color: marker },
      hovertemplate: sideways ? '%{x:,.2~f}<extra></extra>' : '%{y:,.2~f}<extra></extra>',
    }
  })

  // With one series the value is written beside the name, where no threshold line can cross it.
  const names = chart.x.map((name, index) => {
    const value = chart.series.length === 1 ? chart.series[0].y[index] : null
    if (value === null || value === undefined) return plain(name)
    const figure = plain(formatNumber(value))
    return sideways ? `${plain(name)}  ${figure}` : `${plain(name)}<br>${figure}`
  })

  const values = chart.series.flatMap((s) => s.y).filter(Number.isFinite)
  const highest = Math.max(0, ...values, ...chart.thresholds)
  const valueAxis = {
    ...axis(chart.yLabel, color),
    // 200,000 on the ticks, not Plotly's 200k.
    separatethousands: true,
    exponentformat: 'none',
    range: [Math.min(0, ...values) * 1.08, highest * 1.08 || 1],
  }
  const nameAxis = {
    // The names of the bars need no axis title when they run down the side.
    ...axis(sideways ? '' : chart.xLabel, color),
    tickvals: positions,
    ticktext: names,
    tickfont: { size: 12 },
    showgrid: false,
    ...(sideways ? { autorange: 'reversed' } : {}),
  }

  const line = { color: color('--color-ink-soft'), width: 1, dash: 'dash' }
  const shapes = chart.thresholds.map((value) =>
    sideways
      ? { type: 'line', x0: value, x1: value, yref: 'paper', y0: 0, y1: 1, line }
      : { type: 'line', y0: value, y1: value, xref: 'paper', x0: 0, x1: 1, line },
  )
  // 70, 90 and 100 sit close on a phone. Across the top, 70 ends at its line, 90 is centred
  // and 100 starts at its line; the axis title already says percent.
  const lean = { 70: 'right', 100: 'left' }
  const annotations = chart.thresholds.map((value) => ({
    showarrow: false,
    font: { size: 11 },
    ...(sideways
      ? { x: value, yref: 'paper', y: 1, yanchor: 'bottom', xanchor: lean[value] ?? 'center', text: String(value) }
      : { y: value, xref: 'paper', x: 1, xanchor: 'left', text: `${value}%` }),
  }))

  return {
    data,
    height: sideways ? Math.max(240, positions.length * 30 + 110) : 340,
    layout: {
      ...baseLayout(color),
      barmode: 'group',
      xaxis: sideways ? valueAxis : nameAxis,
      yaxis: sideways ? nameAxis : valueAxis,
      shapes,
      annotations,
      margin: { t: 24, r: sideways ? 16 : 36, b: 40, l: 8 },
    },
  }
}

// Profile: x is the measured value, y is pressure, surface at the top (docs/02 section 6).
function profileSpec(chart, color, labels) {
  const depths = chart.series.flatMap((s) => s.y).filter(Number.isFinite)
  const deepest = Math.max(1, ...depths)
  const ends = [-deepest * 0.05, deepest * 1.04]
  return {
    data: chart.series.map((series) => ({
      type: 'scatter',
      mode: 'lines+markers',
      name: plain(series.name),
      x: chart.x,
      y: series.y,
      line: { color: color('--color-deep'), width: 2.5 },
      marker: { color: color('--color-deep'), size: 7 },
      hovertemplate: '%{x}, %{y} dbar<extra></extra>',
    })),
    height: 440,
    layout: {
      ...baseLayout(color),
      xaxis: { ...axis(chart.xLabel, color), side: 'top' },
      yaxis: { ...axis(chart.yLabel, color), range: chart.invertY ? [...ends].reverse() : ends },
      shapes: [
        { type: 'line', xref: 'paper', x0: 0, x1: 1, y0: 0, y1: 0, line: { color: color('--color-deep'), width: 2 } },
      ],
      annotations: [
        { xref: 'paper', x: 0, xanchor: 'left', y: 0, yanchor: chart.invertY ? 'top' : 'bottom', text: plain(labels.seaSurface), showarrow: false, font: { size: 11, color: color('--color-deep') } },
      ],
      margin: { t: 56, r: 12, b: 16, l: 48 },
    },
  }
}

// Line: x in order (weeks or years), one line per series. invertY puts depth downwards.
function lineSpec(chart, color) {
  const seriesColors = ['--color-deep', '--color-edge', '--color-ink', '--color-ink-soft']
  const line = { color: color('--color-ink-soft'), width: 1, dash: 'dash' }
  return {
    data: chart.series.filter((series) => !series.tableOnly).map((series, index) => {
      const tint = color(seriesColors[index % seriesColors.length])
      return {
        type: 'scatter',
        mode: 'lines+markers',
        name: plain(series.name),
        x: chart.x,
        y: series.y,
        line: { color: tint, width: 2 },
        marker: { color: tint, size: 4 },
        hovertemplate: '%{x}: %{y:,.2~f}<extra></extra>',
      }
    }),
    height: 320,
    layout: {
      ...baseLayout(color),
      xaxis: { ...axis(chart.xLabel, color), nticks: 6, ...(chart.x.length < 10 ? { type: 'category' } : {}) },
      // The caption above already says what is measured, so the axis has no title.
      yaxis: { ...axis('', color), ...(chart.invertY ? { autorange: 'reversed' } : {}) },
      shapes: chart.thresholds.map((value) => ({ type: 'line', y0: value, y1: value, xref: 'paper', x0: 0, x1: 1, line })),
      margin: { t: 12, r: 12, b: 40, l: 40 },
    },
  }
}

export function buildSpec(chart, color, labels) {
  if (chart.kind === 'line') return lineSpec(chart, color)
  return chart.kind === 'profile' ? profileSpec(chart, color, labels) : barSpec(chart, color)
}

// A sentence that says what the chart shows, for people who cannot see it.
export function summarise(chart, t) {
  if (chart.kind === 'profile') {
    const [series] = chart.series
    return t('summaryProfile', {
      n: chart.x.length,
      top: formatNumber(series.y[0]),
      bottom: formatNumber(series.y.at(-1)),
      label: chart.xLabel,
      first: formatNumber(chart.x[0]),
      last: formatNumber(chart.x.at(-1)),
    })
  }
  if (chart.kind === 'line') return t('summaryLine')
  if (chart.series.length > 1) {
    return t('summarySeries', { n: chart.x.length, s: chart.series.length })
  }
  const points = chart.series[0].y
    .map((value, index) => ({ value, label: chart.x[index] }))
    .filter((point) => Number.isFinite(point.value))
    .sort((a, b) => b.value - a.value)
  if (points.length === 0) return ''
  return t('summaryBars', {
    n: chart.x.length,
    maxLabel: points[0].label,
    max: formatNumber(points[0].value),
    minLabel: points.at(-1).label,
    min: formatNumber(points.at(-1).value),
  })
}
