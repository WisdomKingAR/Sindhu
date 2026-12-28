import { describe, expect, it } from 'vitest'
import { buildSpec, summarise } from '../src/features/results/chartSpec.js'
import { categoryForStage } from '../src/shared/categories.js'
import { translate } from '../src/shared/i18n/I18nContext.jsx'

const color = (name) => name
const t = (key, values) => translate('en', key, values)
const bar = {
  kind: 'hbar',
  x: ['<a href="https://bad.example">A</a>', 'B', 'B'],
  series: [{ name: 'Stage', y: [135.34, 70, null] }],
  xLabel: 'Taluka',
  yLabel: 'Stage (%)',
  thresholds: [70, 90, 100],
}

describe('category bands', () => {
  it.each([
    [70, 'safe'],
    [70.01, 'semi_critical'],
    [90, 'semi_critical'],
    [100, 'critical'],
    [100.01, 'over_exploited'],
    [null, 'not_computed'],
  ])('%s is %s', (value, category) => expect(categoryForStage(value)).toBe(category))
})

describe('chart spec', () => {
  const spec = buildSpec(bar, color, {})

  it('never passes markup to Plotly', () => {
    expect(spec.layout.yaxis.ticktext[0]).not.toContain('<')
  })

  it('writes each value beside its name, and nothing for a missing one', () => {
    expect(spec.layout.yaxis.ticktext).toEqual([expect.stringMatching(/A.*135\.34$/), 'B  70', 'B'])
  })

  it('groups large numbers in thousands, on the bars, ticks and hover', () => {
    const big = buildSpec({ ...bar, x: ['A'], series: [{ name: 'Recharge', y: [201136.25] }], thresholds: [] }, color, {})
    expect(big.layout.yaxis.ticktext[0]).toBe('A  201,136.25')
    expect(big.layout.xaxis).toMatchObject({ separatethousands: true, exponentformat: 'none' })
    expect(big.data[0].hovertemplate).toContain('%{x:,')
  })

  it('keeps two places with the same name apart', () => {
    expect(spec.data[0].y).toEqual([0, 1, 2])
  })

  it('draws the 70, 90 and 100 lines and colours bars by category', () => {
    expect(spec.layout.shapes.map((shape) => shape.x0)).toEqual([70, 90, 100])
    expect(spec.data[0].marker.color).toEqual(['--color-over', '--color-safe', '--color-saline'])
  })

  it('does not draw a table only series on the line', () => {
    const line = buildSpec(
      { kind: 'line', x: ['2026-01'], series: [{ name: 't', y: [28] }, { name: 'n', y: [165], tableOnly: true }], xLabel: '', yLabel: '', invertY: false, thresholds: [] },
      color,
      {},
    )
    expect(line.data.map((series) => series.name)).toEqual(['t'])
  })

  it('puts the surface at the top of a profile', () => {
    const profile = buildSpec(
      { kind: 'profile', x: [36, 35], series: [{ name: 'p', y: [5, 500] }], xLabel: 'PSU', yLabel: 'dbar', invertY: true, thresholds: [] },
      color,
      { seaSurface: 'Sea surface' },
    )
    const [bottom, top] = profile.layout.yaxis.range
    expect(bottom).toBeGreaterThan(top)
  })

  it('says what the chart shows', () => {
    expect(summarise(bar, t)).toContain('Highest')
    expect(summarise(bar, t)).toContain('135.34')
  })
})
