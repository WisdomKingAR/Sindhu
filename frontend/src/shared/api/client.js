// The only file that talks to the server (contract: docs/02 section 6).
// Everything that comes back is treated as untrusted and reduced to known shapes.
import { httpsUrl } from '../format.js'

export const TIMEOUT_MS = 30_000
// The first recording also loads the speech model.
export const VOICE_TIMEOUT_MS = 180_000
// Reading an answer aloud takes minutes on a laptop processor (docs/15).
export const SPEECH_TIMEOUT_MS = 20 * 60_000

const BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

const STATUS_CODES = {
  422: 'VALIDATION_ERROR',
  429: 'RATE_LIMITED',
  503: 'LLM_UNAVAILABLE',
  404: 'NOT_FOUND',
}

export class ApiError extends Error {
  constructor(code) {
    super(code)
    this.name = 'ApiError'
    this.code = code
  }
}

// A good reply is JSON, or a file when `file` is set. An error is always JSON.
async function request(path, init = {}, timeout = TIMEOUT_MS, file = false) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeout)
  try {
    // Written out in full so a build without the mock flag drops the mock file.
    const transport =
      import.meta.env.VITE_USE_MOCK === 'true' ? (await import('./mock.js')).mockFetch : fetch
    const response = await transport(`${BASE_URL}${path}`, { ...init, signal: controller.signal })
    let body = null
    try {
      body = file && response.ok ? await response.blob() : await response.json()
    } catch (error) {
      if (controller.signal.aborted) throw error
    }
    if (!response.ok) {
      throw new ApiError(body?.error?.code ?? STATUS_CODES[response.status] ?? 'INTERNAL_ERROR')
    }
    if (body === null) throw new ApiError('BAD_RESPONSE')
    return body
  } catch (error) {
    if (error instanceof ApiError) throw error
    throw new ApiError(controller.signal.aborted ? 'TIMEOUT' : 'NETWORK')
  } finally {
    clearTimeout(timer)
  }
}

const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value)
const asText = (value) => (typeof value === 'string' || typeof value === 'number' ? String(value) : '')
const asCell = (value) => (typeof value === 'string' || Number.isFinite(value) ? value : null)
const asList = (value) => (Array.isArray(value) ? value : [])
const asTexts = (value) => asList(value).map(asText).filter(Boolean)

function toChart(chart) {
  if (!isObject(chart) || typeof chart.kind !== 'string') return null
  const series = asList(chart.series)
    .filter(isObject)
    .map((item) => ({ name: asText(item.name), y: asList(item.y).map(asCell), tableOnly: item.table_only === true }))
  const x = asList(chart.x)
  // Headings with nothing under them are not a chart.
  if (x.length === 0 || series.every((item) => item.y.length === 0)) return null
  return {
    kind: chart.kind,
    x: x.map(asCell),
    series,
    xLabel: asText(chart.x_label),
    yLabel: asText(chart.y_label),
    invertY: chart.invert_y === true,
    thresholds: asList(chart.thresholds).filter(Number.isFinite),
  }
}

function toSource(source) {
  return {
    title: asText(source.title),
    url: asText(source.url),
    period: asText(source.period),
    retrievedOn: asText(source.retrieved_on),
  }
}

function toQuery(query) {
  if (!isObject(query)) return null
  return {
    id: asText(query.id),
    plan: isObject(query.plan) ? query.plan : {},
    sql: asText(query.sql),
    rowCount: Number.isFinite(query.row_count) ? query.row_count : null,
  }
}

// Links that are not https are dropped, not shown.
function toWeb(web) {
  if (!isObject(web) || typeof web.text !== 'string' || !web.text.trim()) return null
  const links = asList(web.links)
    .filter(isObject)
    .flatMap((link) => {
      const url = httpsUrl(link.url)
      return url ? [{ title: asText(link.title), url, host: new URL(url).hostname }] : []
    })
  return { text: web.text, links, ours: asText(web.ours) || null }
}

export function toAnswer(body) {
  if (!isObject(body) || !['answer', 'clarify', 'refuse'].includes(body.type)) {
    throw new ApiError('BAD_RESPONSE')
  }
  if (typeof body.text !== 'string') throw new ApiError('BAD_RESPONSE')
  return {
    type: body.type,
    language: /^[a-z]{2,3}$/.test(body.language) ? body.language : 'en',
    text: body.text,
    chart: toChart(body.chart),
    sources: asList(body.sources).filter(isObject).map(toSource),
    query: toQuery(body.query),
    warnings: asTexts(body.warnings),
    suggestions: asTexts(body.suggestions),
    web: body.type === 'refuse' ? toWeb(body.web) : null,
  }
}

export async function askQuestion({ sessionId, message, language }) {
  const body = await request('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message, language }),
  })
  return toAnswer(body)
}

// The contract does not fix the catalog's shape. We read `languages` and `beta_languages`
// as lists of codes, and ignore anything else.
export async function getCatalog() {
  const body = await request('/api/catalog')
  return {
    languages: [...asTexts(body?.languages), ...asTexts(body?.beta_languages)],
  }
}

// Which languages the server can write down. Both lists are empty without a speech model.
export async function getVoice() {
  const body = await request('/api/voice')
  return {
    languages: asTexts(body?.languages),
    betaLanguages: asTexts(body?.beta_languages),
    maxSeconds: body?.max_seconds > 0 && Number.isFinite(body.max_seconds) ? body.max_seconds : 30,
  }
}

export async function transcribe({ audio, language }) {
  const body = await request(
    `/api/voice/transcribe?language=${encodeURIComponent(language)}`,
    { method: 'POST', headers: { 'Content-Type': 'audio/wav' }, body: audio },
    VOICE_TIMEOUT_MS,
  )
  if (typeof body?.text !== 'string') throw new ApiError('BAD_RESPONSE')
  return body.text.trim()
}

// Which languages the server can read aloud. Empty without a speech model.
export async function getSpeech() {
  const body = await request('/api/speech')
  return {
    languages: asTexts(body?.languages),
    maxChars: body?.max_chars > 0 && Number.isFinite(body.max_chars) ? body.max_chars : 0,
  }
}

export async function speak({ text, language }) {
  const audio = await request(
    '/api/speech',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language }),
    },
    SPEECH_TIMEOUT_MS,
    true,
  )
  if (!audio.size) throw new ApiError('BAD_RESPONSE')
  return audio
}
