import { readFileSync } from 'node:fs'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { askQuestion, getCatalog, TIMEOUT_MS, toAnswer } from '../src/shared/api/client.js'

const respond = (status, body) => ({
  ok: status < 400,
  status,
  json: async () => {
    if (body === undefined) throw new SyntaxError('no body')
    return body
  },
})
const stubFetch = (implementation) => {
  const spy = vi.fn(implementation)
  vi.stubGlobal('fetch', spy)
  return spy
}
const ask = () => askQuestion({ sessionId: 'abc', message: 'hi', language: 'auto' })

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('askQuestion', () => {
  it('posts the body named in the contract to /api/chat', async () => {
    const spy = stubFetch(async () => respond(200, { type: 'refuse', language: 'en', text: 'No' }))
    await ask()
    const [url, init] = spy.mock.calls[0]
    expect(url).toBe('http://localhost:8000/api/chat')
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body)).toEqual({ session_id: 'abc', message: 'hi', language: 'auto' })
  })

  it('uses the error code the server sends', async () => {
    stubFetch(async () => respond(429, { error: { code: 'RATE_LIMITED', message: 'slow down' } }))
    await expect(ask()).rejects.toMatchObject({ code: 'RATE_LIMITED' })
  })

  it('falls back to the HTTP status when there is no error body', async () => {
    stubFetch(async () => respond(503))
    await expect(ask()).rejects.toMatchObject({ code: 'LLM_UNAVAILABLE' })
  })

  it('reports an unreachable server', async () => {
    stubFetch(async () => {
      throw new TypeError('Failed to fetch')
    })
    await expect(ask()).rejects.toMatchObject({ code: 'NETWORK' })
  })

  it('gives up after 30 seconds', async () => {
    vi.useFakeTimers()
    stubFetch(
      (url, { signal }) =>
        new Promise((resolve, reject) => signal.addEventListener('abort', () => reject(new Error('aborted')))),
    )
    const outcome = expect(ask()).rejects.toMatchObject({ code: 'TIMEOUT' })
    await vi.advanceTimersByTimeAsync(TIMEOUT_MS)
    await outcome
    expect(TIMEOUT_MS).toBe(30_000)
  })

  it('refuses a reply it cannot read', async () => {
    stubFetch(async () => respond(200, { type: 'surprise', text: 'x' }))
    await expect(ask()).rejects.toMatchObject({ code: 'BAD_RESPONSE' })
  })
})

describe('toAnswer', () => {
  it('keeps only strings and numbers from the server', () => {
    const answer = toAnswer({
      type: 'answer',
      language: '"><script>',
      text: 'ok',
      chart: { kind: 'bar', x: ['a', { evil: 1 }], series: [{ name: 'n', y: [1, {}] }] },
      sources: ['junk', { title: 't', url: 'https://example.org' }],
      warnings: ['w', { a: 1 }],
      suggestions: null,
    })
    expect(answer.language).toBe('en')
    expect(answer.chart.x).toEqual(['a', null])
    expect(answer.chart.series[0].y).toEqual([1, null])
    expect(answer.sources).toHaveLength(1)
    expect(answer.warnings).toEqual(['w'])
    expect(answer.suggestions).toEqual([])
    expect(answer.query).toBeNull()
  })

  it('drops a chart with no series', () => {
    expect(toAnswer({ type: 'answer', text: 'ok', chart: { kind: 'bar', x: [] } }).chart).toBeNull()
  })
})

describe('getCatalog', () => {
  it('reads language codes from the catalog', async () => {
    stubFetch(async () => respond(200, { languages: ['en', 'gu'], beta_languages: ['kn'] }))
    expect((await getCatalog()).languages).toEqual(['en', 'gu', 'kn'])
  })
})

describe('.env.example', () => {
  it('calls the API unless sample data is asked for', () => {
    expect(readFileSync('.env.example', 'utf8')).toMatch(/^VITE_USE_MOCK=false\r?$/m)
  })
})
