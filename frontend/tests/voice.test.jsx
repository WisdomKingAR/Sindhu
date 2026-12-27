import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App.jsx'
import { encodeWav, toWav } from '../src/features/voice/recorder.js'
import { getVoice, transcribe } from '../src/shared/api/client.js'
import { mockFetch } from '../src/shared/api/mock.js'
import { STRINGS } from '../src/shared/i18n/strings.js'

// jsdom has no microphone. The recorder itself is tested at the bottom with stubs.
const mic = vi.hoisted(() => ({ able: true, start: null, stop: null, cancel: null }))
vi.mock('../src/features/voice/recorder.js', async (actual) => ({
  ...(await actual()),
  canRecord: () => mic.able,
  startRecording: (...args) => mic.start(...args),
}))

const respond = (status, body) => ({ ok: status < 400, status, json: async () => body })
const HEARD = 'नाशिक जिल्ह्यात भूजल किती आहे'
let capabilities
let chat
let speech
let requests

beforeEach(() => {
  localStorage.clear()
  sessionStorage.clear()
  mic.able = true
  mic.stop = vi.fn(async () => new Blob(['recorded']))
  mic.cancel = vi.fn()
  mic.start = vi.fn(async () => ({ stop: mic.stop, cancel: mic.cancel }))
  capabilities = { languages: ['hi', 'mr'], beta_languages: ['gu'], max_seconds: 30 }
  chat = vi.fn(async () => respond(200, { type: 'refuse', language: 'en', text: 'No' }))
  speech = vi.fn(async () => respond(200, { language: 'hi', text: HEARD }))
  requests = []
  stubAudio(1)
  vi.stubGlobal('fetch', async (url, init) => {
    requests.push(url)
    if (url.endsWith('/api/catalog')) return respond(200, { languages: ['en', 'hi', 'mr'] })
    if (url.endsWith('/api/voice')) return respond(200, capabilities)
    if (url.includes('/api/voice/transcribe')) return speech(url, init)
    return chat(JSON.parse(init.body))
  })
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

// Just enough of the Web Audio API to turn a "decoded" recording into samples.
function stubAudio(seconds) {
  const rendered = []
  vi.stubGlobal(
    'AudioContext',
    class {
      decodeAudioData = async () => ({ duration: seconds })
      close = async () => {}
    },
  )
  vi.stubGlobal(
    'OfflineAudioContext',
    class {
      constructor(channels, length, rate) {
        rendered.push({ channels, length, rate })
        this.length = length
      }
      createBufferSource = () => ({ connect() {}, start() {} })
      startRendering = async () => ({ getChannelData: () => new Float32Array(this.length) })
    },
  )
  return rendered
}

const box = () => screen.getByRole('textbox')
const button = (name) => screen.getByRole('button', { name })
const tap = (name) => fireEvent.click(button(name))
const answerIn = (value) => fireEvent.change(screen.getByRole('combobox'), { target: { value } })
const HINDI_MIC = 'हिंदी में बोलें'

async function openInHindi() {
  render(<App />)
  tap('हिंदी')
  return screen.findByRole('button', { name: HINDI_MIC })
}

async function speakAndStop() {
  fireEvent.click(await openInHindi())
  fireEvent.click(await screen.findByRole('button', { name: 'रोकें' }))
}

describe('the microphone', () => {
  it('is hidden while the chosen language is English', async () => {
    render(<App />)
    await waitFor(() => expect(requests.some((url) => url.endsWith('/api/voice'))).toBe(true))
    await act(async () => {})
    expect(screen.queryByRole('button', { name: /Speak/ })).toBeNull()
  })

  it('follows the answer language, and the screen language when that is Auto', async () => {
    render(<App />)
    answerIn('mr')
    expect(await screen.findByRole('button', { name: 'Speak in मराठी' })).toBeTruthy()
    answerIn('auto')
    expect(screen.queryByRole('button', { name: /Speak/ })).toBeNull()
    tap('हिंदी')
    expect(button(HINDI_MIC)).toBeTruthy()
    answerIn('en')
    expect(screen.queryByRole('button', { name: HINDI_MIC })).toBeNull()
  })

  it('is hidden when the server has no speech model', async () => {
    capabilities = { languages: [], beta_languages: [], max_seconds: 30 }
    render(<App />)
    tap('हिंदी')
    await waitFor(() => expect(requests.some((url) => url.endsWith('/api/voice'))).toBe(true))
    await act(async () => {})
    expect(screen.queryByRole('button', { name: HINDI_MIC })).toBeNull()
  })

  it('is hidden, and nothing is asked, when the browser cannot record', async () => {
    mic.able = false
    render(<App />)
    tap('हिंदी')
    await act(async () => {})
    expect(screen.queryByRole('button', { name: HINDI_MIC })).toBeNull()
    expect(requests.some((url) => url.endsWith('/api/voice'))).toBe(false)
  })

  it('puts the words in the box to be corrected, and does not send them', async () => {
    await speakAndStop()
    await waitFor(() => expect(box().value).toBe(HEARD))
    expect(screen.getByText(/भेजने से पहले शब्द जाँचें/)).toBeTruthy()
    expect(chat).not.toHaveBeenCalled()
    const [url, init] = speech.mock.calls[0]
    expect(url).toBe('http://localhost:8000/api/voice/transcribe?language=hi')
    expect(init.headers['Content-Type']).toBe('audio/wav')
    expect(init.body.type).toBe('audio/wav')
    tap('भेजें')
    await waitFor(() => expect(chat.mock.calls[0][0].message).toBe(HEARD))
  })

  it('adds to what was already typed, within 500 characters', async () => {
    const mike = await openInHindi()
    fireEvent.change(box(), { target: { value: 'x'.repeat(495) } })
    fireEvent.click(mike)
    fireEvent.click(await screen.findByRole('button', { name: 'रोकें' }))
    await waitFor(() => expect(box().value).toHaveLength(500))
    expect(box().value.startsWith(`${'x'.repeat(495)} `)).toBe(true)
  })

  it.each([
    ['NotAllowedError', /माइक्रोफ़ोन बंद है/],
    ['NotFoundError', /चालू नहीं हो सका/],
  ])('says why it could not start (%s)', async (name, message) => {
    mic.start = vi.fn(async () => {
      throw new DOMException('no', name)
    })
    fireEvent.click(await openInHindi())
    expect(await screen.findByText(message)).toBeTruthy()
    expect(button(HINDI_MIC).disabled).toBe(false)
  })

  it.each([
    [503, 'VOICE_UNAVAILABLE', /अभी उपलब्ध नहीं है/],
    [422, 'VALIDATION_ERROR', /30 सेकंड तक बोलें/],
    [500, 'INTERNAL_ERROR', /लिखा नहीं जा सका/],
  ])('explains a %s reply', async (status, code, message) => {
    speech.mockImplementation(async () => respond(status, { error: { code } }))
    await speakAndStop()
    expect(await screen.findByText(message)).toBeTruthy()
    expect(box().value).toBe('')
  })

  it('says when no words were heard', async () => {
    speech.mockImplementation(async () => respond(200, { language: 'hi', text: '  ' }))
    await speakAndStop()
    expect(await screen.findByText(/कोई शब्द सुनाई नहीं दिया/)).toBeTruthy()
  })

  it('stops by itself at the time limit', async () => {
    const mike = await openInHindi()
    vi.useFakeTimers()
    await act(async () => fireEvent.click(mike))
    expect(mic.stop).not.toHaveBeenCalled()
    await act(async () => vi.advanceTimersByTimeAsync(30_000))
    expect(mic.stop).toHaveBeenCalledTimes(1)
  })

  it('lets go of the microphone when the language changes mid-recording', async () => {
    fireEvent.click(await openInHindi())
    await screen.findByRole('button', { name: 'रोकें' })
    tap('मराठी')
    expect(mic.cancel).toHaveBeenCalledTimes(1)
    expect(button('मराठी भाषेत बोला')).toBeTruthy()
    expect(speech).not.toHaveBeenCalled()
  })
})

describe('strings', () => {
  it('has every English line in Hindi and Marathi too', () => {
    expect(Object.keys(STRINGS.hi)).toEqual(Object.keys(STRINGS.en))
    expect(Object.keys(STRINGS.mr)).toEqual(Object.keys(STRINGS.en))
  })
})

describe('the voice requests', () => {
  it('keeps only known shapes from the server', async () => {
    capabilities = { languages: ['hi', {}], beta_languages: null, max_seconds: 'long' }
    expect(await getVoice()).toEqual({ languages: ['hi'], betaLanguages: [], maxSeconds: 30 })
  })

  it('refuses a reply with no text', async () => {
    speech.mockImplementation(async () => respond(200, {}))
    await expect(transcribe({ audio: new Blob(), language: 'hi' })).rejects.toMatchObject({
      code: 'BAD_RESPONSE',
    })
  })

  it('gets no microphone from the sample mock', async () => {
    const body = await (await mockFetch('http://localhost:8000/api/voice')).json()
    expect(body.languages).toEqual([])
  })
})

const bytes = (blob) =>
  new Promise((resolve) => {
    const reader = new FileReader()
    reader.onload = () => resolve(new DataView(reader.result))
    reader.readAsArrayBuffer(blob)
  })
const ascii = (view, at) => String.fromCharCode(...[0, 1, 2, 3].map((i) => view.getUint8(at + i)))

describe('the WAV file', () => {
  it('is 16 kHz mono 16-bit, with loud samples clipped', async () => {
    const view = await bytes(encodeWav(new Float32Array([0, 1, -1, 2, -2])))
    expect([ascii(view, 0), ascii(view, 8), ascii(view, 36)]).toEqual(['RIFF', 'WAVE', 'data'])
    expect(view.getUint16(20, true)).toBe(1) // PCM
    expect(view.getUint16(22, true)).toBe(1) // one channel
    expect(view.getUint32(24, true)).toBe(16000)
    expect(view.getUint16(34, true)).toBe(16)
    expect(view.getUint32(40, true)).toBe(10)
    expect(view.byteLength).toBe(54)
    const samples = [0, 1, 2, 3, 4].map((i) => view.getInt16(44 + i * 2, true))
    expect(samples).toEqual([0, 32767, -32768, 32767, -32768])
  })

  it.each([
    [2, 32000],
    [30.4, 480000], // a recording that ran over is cut at the limit
  ])('resamples %s seconds to one channel at 16 kHz', async (seconds, length) => {
    const rendered = stubAudio(seconds)
    const wav = await toWav(new Blob(['x']), 30)
    expect(rendered).toEqual([{ channels: 1, length, rate: 16000 }])
    expect(wav.size).toBe(44 + length * 2)
  })
})
