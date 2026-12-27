import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App.jsx'
import { buildReply } from '../src/shared/api/mock.js'

// Plotly needs a real canvas; its input is tested in chart.test.js.
const plot = vi.hoisted(() => ({ broken: false }))
vi.mock('../src/features/results/PlotlyChart.jsx', () => ({
  default: () => {
    if (plot.broken) throw new Error('cannot draw')
    return <div data-testid="plot" />
  },
}))

const respond = (status, body) => ({ ok: status < 400, status, json: async () => body })
let chat

beforeEach(() => {
  plot.broken = false
  localStorage.clear()
  sessionStorage.clear()
  chat = vi.fn(async ({ message, language }) => respond(200, buildReply(message, language)))
  vi.stubGlobal('fetch', async (url, init) =>
    url.endsWith('/api/catalog')
      ? respond(200, { languages: ['en', 'hi', 'mr', 'gu'] })
      : chat(JSON.parse(init.body)),
  )
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const box = () => screen.getByRole('textbox')
const type = (value) => fireEvent.change(box(), { target: { value } })
const tap = (name) => fireEvent.click(screen.getByRole('button', { name }))
const example = 'Which talukas in Jalgaon district are over-exploited?'
const serve = (body) => chat.mockImplementation(async () => respond(200, body))
const reply = (fields) => ({ type: 'answer', language: 'en', text: 'Done', ...fields })

describe('first visit', () => {
  it('offers three examples, one in Marathi', () => {
    render(<App />)
    const list = screen.getByRole('list', { name: 'Example questions' })
    const buttons = within(list).getAllByRole('button')
    expect(buttons).toHaveLength(3)
    expect(buttons[2].getAttribute('lang')).toBe('mr')
  })

  it('adds only the beta languages the catalog returns, marked beta', async () => {
    render(<App />)
    await screen.findByRole('option', { name: 'ગુજરાતી (beta)' })
    const options = within(screen.getByRole('combobox')).getAllByRole('option')
    expect(options.map((o) => o.value)).toEqual(['auto', 'en', 'hi', 'mr', 'gu'])
  })
})

describe('an answer', () => {
  it('shows text, chart, warnings, source and query', async () => {
    render(<App />)
    tap(example)
    expect(screen.getAllByText('Reading your question').length).toBeGreaterThan(0)
    await screen.findByRole('link', { name: /Open the source/ })
    expect(chat.mock.calls[0][0]).toMatchObject({ message: example, language: 'auto' })
    expect(chat.mock.calls[0][0].session_id).toMatch(/^[0-9a-f-]{36}$/)
    expect(await screen.findByTestId('plot')).toBeTruthy()
    const link = screen.getByRole('link', { name: /Open the source/ })
    expect(link.getAttribute('rel')).toBe('noopener noreferrer')
    expect(screen.getByText('2025 assessment')).toBeTruthy()
    expect(screen.getByText('Show the query')).toBeTruthy()
    expect(screen.getByText(/divides the result among talukas/)).toBeTruthy()
    // The values are also a table, for people who cannot see the chart.
    expect(screen.getByRole('rowheader', { name: 'Raver' })).toBeTruthy()
  })

  it('shows a category change as a table with names, not only colours', async () => {
    render(<App />)
    type('Which talukas in Amravati changed category between 2024 and 2025?')
    tap('Send')
    const row = (await screen.findByRole('rowheader', { name: 'Nandgaon' })).closest('tr')
    expect(row.textContent).toContain('Semi-critical')
    expect(row.textContent).toContain('Safe')
    expect(row.textContent).toContain('72.2')
    expect(row.textContent).toContain('67.08')
  })

  it('shows a single value with its category', async () => {
    render(<App />)
    type('Is Nashik safe?')
    tap('Send')
    expect(await screen.findByText('57.59')).toBeTruthy()
    expect(screen.getByText('Safe')).toBeTruthy()
  })

  it('marks the answer with the response language', async () => {
    render(<App />)
    tap('नाशिक जिल्ह्यात भूजल किती सुरक्षित आहे?')
    const text = await screen.findByText(/नाशिक जिल्हा एकूण/, { selector: 'p:not(.sr-only)' })
    expect(text.getAttribute('lang')).toBe('mr')
  })

  it('renders markup from the server as plain text and hides unsafe links', async () => {
    serve(
      reply({
        text: '<img src=x onerror=alert(1)>',
        sources: [{ title: 'Bad', url: 'javascript:alert(1)', period: 'p', retrieved_on: 'd' }],
      }),
    )
    const { container } = render(<App />)
    type('hello')
    tap('Send')
    await screen.findByText(/Link hidden/)
    expect(container.querySelector('img')).toBeNull()
    expect(screen.queryByRole('link')).toBeNull()
  })

  it('lists the values when the chart cannot be drawn', async () => {
    plot.broken = true
    const quiet = vi.spyOn(console, 'error').mockImplementation(() => {})
    render(<App />)
    tap(example)
    expect(await screen.findByText(/The chart could not be drawn/)).toBeTruthy()
    expect(screen.getByRole('rowheader', { name: 'Raver' })).toBeTruthy()
    expect(screen.getByRole('link', { name: /Open the source/ })).toBeTruthy()
    quiet.mockRestore()
  })

  it('shows a chart kind it cannot draw as a table', async () => {
    serve(reply({ chart: { kind: 'line', x: [2024, 2025], series: [{ name: 'Stage', y: [72.2, null] }] } }))
    render(<App />)
    type('trend')
    tap('Send')
    expect(await screen.findByRole('rowheader', { name: '2025' })).toBeTruthy()
    expect(screen.getByText('Not computed')).toBeTruthy()
  })

  it('writes large numbers in a table the way the answer text does', async () => {
    serve(reply({ chart: { kind: 'table', x: ['A'], series: [{ name: 'Recharge', y: [201136.25] }] } }))
    render(<App />)
    type('recharge')
    tap('Send')
    expect(await screen.findByRole('cell', { name: '201,136.25' })).toBeTruthy()
  })

  it('does not call a saline unit "Not computed" as a category', async () => {
    const chart = { kind: 'stat', x: ['A'], series: [{ name: 'Stage', y: [null] }], thresholds: [70, 90, 100] }
    serve(reply({ text: 'A is Saline.', chart }))
    render(<App />)
    type('A?')
    tap('Send')
    await screen.findByText('A is Saline.', { selector: 'p:not(.sr-only)' })
    // Once, as the missing value. Not a second time as a category.
    expect(screen.getAllByText('Not computed')).toHaveLength(1)
  })

  it.each([
    ['line', 'Stage of extraction (%)'],
    ['stacked', 'ham'],
  ])('says the metric and unit above a %s table', async (kind, label) => {
    serve(reply({ chart: { kind, x: ['2025'], y_label: label, series: [{ name: 'Pune', y: [1] }] } }))
    render(<App />)
    type('trend')
    tap('Send')
    expect(await screen.findByText(label)).toBeTruthy()
  })

  it('draws no chart for an empty one', async () => {
    serve(reply({ chart: { kind: 'hbar', x: [], series: [{ name: 'Stage', y: [] }], thresholds: [70, 90, 100] } }))
    render(<App />)
    type('none')
    tap('Send')
    expect(await screen.findByText('This answer has no chart.')).toBeTruthy()
    expect(screen.queryByTestId('plot')).toBeNull()
    expect(screen.queryByRole('table')).toBeNull()
  })

  it('does not send a saved beta language the catalog no longer offers', async () => {
    localStorage.setItem('sindhu.answer', 'kn')
    render(<App />)
    tap(example)
    await screen.findByRole('link', { name: /Open the source/ })
    expect(chat.mock.calls[0][0].language).toBe('auto')
  })

  it('on a wide screen puts the result beside the chat', async () => {
    vi.stubGlobal('matchMedia', (query) => ({
      matches: query.includes('min-width'),
      addEventListener() {},
      removeEventListener() {},
    }))
    render(<App />)
    const panel = screen.getByRole('region', { name: 'Result' })
    expect(within(panel).getByText('Groundwater categories')).toBeTruthy()
    tap(example)
    await within(panel).findByRole('link', { name: /Open the source/ })
    expect(screen.getByRole('button', { name: 'Show this result' }).getAttribute('aria-pressed')).toBe('true')
  })
})

describe('a wide screen after no new result', () => {
  beforeEach(() => {
    vi.stubGlobal('matchMedia', (query) => ({
      matches: query.includes('min-width'),
      addEventListener() {},
      removeEventListener() {},
    }))
  })

  it.each([
    ['refusal', () => respond(200, reply({ type: 'refuse', text: 'No' }))],
    ['clarify', () => respond(200, reply({ type: 'clarify', text: 'Which?' }))],
    ['error', () => respond(500, {})],
  ])('marks the older chart as earlier after a %s', async (_, next) => {
    render(<App />)
    tap(example)
    const panel = screen.getByRole('region', { name: 'Result' })
    await within(panel).findByRole('link', { name: /Open the source/ })
    expect(within(panel).queryByText('Earlier result')).toBeNull()
    chat.mockImplementationOnce(async () => next())
    type('again')
    tap('Send')
    expect(await within(panel).findByText('Earlier result')).toBeTruthy()
    tap('हिंदी')
    expect(within(panel).getByText('पहले का नतीजा')).toBeTruthy()
    tap('मराठी')
    expect(within(panel).getByText('आधीचा निकाल')).toBeTruthy()
  })
})

describe('clarify and refuse', () => {
  it('offers choices that can be tapped', async () => {
    render(<App />)
    type('Is groundwater safe?')
    tap('Send')
    tap((await screen.findByRole('button', { name: /Is groundwater in Nashik district safe/ })).textContent)
    await waitFor(() => expect(chat).toHaveBeenCalledTimes(2))
  })

  it('gives a plain reason and suggestions when refusing', async () => {
    render(<App />)
    type('Will Pune run out of water in 2030?')
    tap('Send')
    await screen.findAllByText(/I cannot forecast/)
    expect(screen.getByRole('button', { name: 'Compare Pune and Nashik districts' })).toBeTruthy()
  })
})

describe('errors', () => {
  it('says what happened, keeps the typed text and retries', async () => {
    chat.mockImplementationOnce(async () => respond(429, { error: { code: 'RATE_LIMITED' } }))
    render(<App />)
    type('Compare Pune and Nashik')
    tap('Send')
    await screen.findByRole('button', { name: 'Retry' })
    expect(screen.getAllByText(/Too many questions/).length).toBeGreaterThan(0)
    await waitFor(() => expect(box().value).toBe('Compare Pune and Nashik'))
    tap('Retry')
    await screen.findByRole('link', { name: /Open the source/ })
    expect(screen.queryByRole('button', { name: 'Retry' })).toBeNull()
  })
})

describe('the daily limit', () => {
  it.each([
    [null, /try again tomorrow/],
    ['हिंदी', /कल फिर कोशिश करें/],
    ['मराठी', /उद्या पुन्हा प्रयत्न करा/],
  ])('says to come back tomorrow (%s)', async (language, message) => {
    chat.mockImplementation(async () => respond(429, { error: { code: 'DAILY_LIMIT' } }))
    render(<App />)
    if (language) tap(language)
    type('hello')
    fireEvent.keyDown(box(), { key: 'Enter' })
    expect((await screen.findAllByText(message)).length).toBeGreaterThan(0)
    expect(screen.queryByText(/Wait a minute|एक मिनट|एक मिनिट/)).toBeNull()
  })
})

describe('composer', () => {
  it('sends on Enter but not on Shift+Enter or while composing', async () => {
    render(<App />)
    type('नाशिक')
    fireEvent.keyDown(box(), { key: 'Enter', shiftKey: true })
    fireEvent.keyDown(box(), { key: 'Enter', isComposing: true })
    fireEvent.keyDown(box(), { key: 'Enter', keyCode: 229 })
    expect(chat).not.toHaveBeenCalled()
    fireEvent.keyDown(box(), { key: 'Enter' })
    await waitFor(() => expect(chat).toHaveBeenCalledTimes(1))
  })

  it('is limited to 500 characters and sends nothing when empty', () => {
    render(<App />)
    expect(box().maxLength).toBe(500)
    expect(screen.getByRole('button', { name: 'Send' }).disabled).toBe(true)
  })

  it('switches the interface to Hindi and Marathi', () => {
    render(<App />)
    tap('हिंदी')
    expect(screen.getByRole('button', { name: 'भेजें' })).toBeTruthy()
    expect(document.documentElement.lang).toBe('hi')
    tap('मराठी')
    expect(screen.getByRole('button', { name: 'पाठवा' })).toBeTruthy()
  })
})
