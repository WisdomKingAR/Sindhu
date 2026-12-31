import { describe, expect, it } from 'vitest'
import { translate } from '../../shared/i18n/I18nContext.jsx'
import { toCsv } from './csv.js'

const t = (key) => translate('en', key)

const chartOf = (kind, x, series, extra = {}) => ({
  kind,
  x,
  series: series.map((item) => ({ tableOnly: false, ...item })),
  xLabel: '',
  yLabel: '',
  thresholds: [],
  ...extra,
})

const lines = (chart, extra = {}) =>
  toCsv({ chart, sources: [], warnings: [], ...extra }, t)
    .slice(1)
    .split('\r\n')

describe('toCsv', () => {
  it('starts with a BOM and ends lines with CRLF, so Excel reads Devanagari', () => {
    const file = toCsv(
      { chart: chartOf('bar', ['नाशिक'], [{ name: 'उपसा (%)', y: [57.59] }]), sources: [], warnings: [] },
      t,
    )
    expect(file).toBe('\uFEFF"Item","उपसा (%)"\r\n"नाशिक",57.59\r\n')
  })

  it('writes the table as shown: unit line, every series, numbers unformatted, null empty', () => {
    const chart = chartOf(
      'line',
      ['2024', '2025'],
      [
        { name: 'Level', y: [-3.25, null] },
        { name: 'Extraction (ham)', y: [201136.25, 0], tableOnly: true },
      ],
      { xLabel: 'Year', yLabel: 'Water level (m)' },
    )
    expect(lines(chart)).toEqual([
      '"Water level (m)"',
      '"Year","Level","Extraction (ham)"',
      '"2024",-3.25,201136.25',
      '"2025",,0',
      '',
    ])
  })

  it('lays a profile out with depth down the side', () => {
    const chart = chartOf('profile', [36.2, 35.9], [{ name: 'Profile', y: [5, 100] }], {
      xLabel: 'Salinity (PSU)',
      yLabel: 'Pressure (dbar)',
    })
    expect(lines(chart)).toEqual(['"Pressure (dbar)","Salinity (PSU)"', '5,36.2', '100,35.9', ''])
  })

  it('writes a stat card with its label and category', () => {
    const chart = chartOf('stat', ['Nashik', 'Pune'], [{ name: 'Stage', y: [57.59, null] }], {
      yLabel: 'Stage of extraction (%)',
      thresholds: [70, 90, 100],
    })
    expect(lines(chart)).toEqual([
      '"Item","Stage of extraction (%)","Groundwater categories"',
      '"Nashik",57.59,"Safe"',
      '"Pune",,',
      '',
    ])
  })

  it('names categories the way the table does', () => {
    const chart = chartOf('table', ['Nandgaon'], [{ name: '2024', y: ['semi_critical'] }], {
      xLabel: 'Taluka',
    })
    expect(lines(chart)[1]).toBe('"Nandgaon","Semi-critical"')
  })

  it('quotes text and stops it running as a formula', () => {
    const chart = chartOf('bar', ['=1+1', '+a', '-2+3', '@x', 'say "hi", ok'], [{ name: 'n', y: [-1, 2, 3, 4, 5] }])
    expect(lines(chart).slice(1, 6)).toEqual([
      '"\'=1+1",-1',
      '"\'+a",2',
      '"\'-2+3",3',
      '"\'@x",4',
      '"say ""hi"", ok",5',
    ])
  })

  it('ends with each source and the warnings', () => {
    const chart = chartOf('bar', ['a'], [{ name: 'n', y: [1] }])
    const sources = [
      { title: 'Assessment 2025 (CGWB)', period: '2025 assessment', url: 'https://cgwb.gov.in/x' },
      { title: 'Odd', period: '2024', url: 'javascript:alert(1)' },
    ]
    expect(lines(chart, { sources, warnings: ['Boundaries can change.'] }).slice(2)).toEqual([
      '',
      '"Sources","Period","Link"',
      '"Assessment 2025 (CGWB)","2025 assessment","https://cgwb.gov.in/x"',
      '"Odd","2024","Link hidden because it is not a secure https address."',
      '',
      '"Please note"',
      '"Boundaries can change."',
      '',
    ])
  })
})
