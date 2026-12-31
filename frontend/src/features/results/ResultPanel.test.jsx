import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { I18nProvider } from '../../shared/i18n/I18nContext.jsx'
import ResultPanel from './ResultPanel.jsx'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

const response = (chart) => ({ language: 'en', chart, sources: [], warnings: [], query: null })
const stat = {
  kind: 'stat',
  x: ['Nashik'],
  series: [{ name: 'Stage', y: [57.59], tableOnly: false }],
  xLabel: '',
  yLabel: 'Stage (%)',
  thresholds: [],
}
const show = (chart, lang = 'en') =>
  render(
    <I18nProvider lang={lang}>
      <ResultPanel response={response(chart)} />
    </I18nProvider>,
  )

describe('Download CSV', () => {
  it('saves the chart as a CSV file', async () => {
    let saved
    URL.createObjectURL = vi.fn((blob) => {
      saved = blob
      return 'blob:csv'
    })
    URL.revokeObjectURL = vi.fn()
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    show(stat)

    fireEvent.click(screen.getByRole('button', { name: 'Download CSV' }))

    expect(click.mock.contexts[0].download).toBe('sindhu-data.csv')
    expect(saved.type).toBe('text/csv;charset=utf-8')
    expect(await saved.text()).toContain('"Nashik",57.59')
  })

  it('is labelled in the screen language', () => {
    show(stat, 'mr')
    expect(screen.getByRole('button', { name: 'CSV डाउनलोड करा' })).toBeTruthy()
  })

  it('is absent when there is no chart', () => {
    show(null)
    expect(screen.queryByRole('button', { name: 'Download CSV' })).toBeNull()
  })
})
