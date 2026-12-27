import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App.jsx'
import { getSpeech } from '../src/shared/api/client.js'
import { mockFetch } from '../src/shared/api/mock.js'

const respond = (status, body) => ({
  ok: status < 400,
  status,
  json: async () => body,
  blob: async () => body,
})
const AUDIO = new Blob(['RIFF'], { type: 'audio/wav' })
let capabilities
let reply
let speak
let requests

beforeEach(() => {
  localStorage.clear()
  sessionStorage.clear()
  capabilities = { languages: ['en', 'gu'], max_chars: 600 }
  reply = { type: 'answer', language: 'en', text: 'Stage of extraction 45.12%.' }
  speak = vi.fn(async () => respond(200, AUDIO))
  requests = []
  vi.stubGlobal('URL', Object.assign(URL, {
    createObjectURL: vi.fn(() => 'blob:answer'),
    revokeObjectURL: vi.fn(),
  }))
  vi.stubGlobal('fetch', async (url, init) => {
    requests.push(url)
    if (url.endsWith('/api/catalog')) return respond(200, { languages: ['en', 'hi', 'mr'] })
    if (url.endsWith('/api/voice')) return respond(200, {})
    if (url.endsWith('/api/speech')) {
      return init?.method === 'POST' ? speak(JSON.parse(init.body)) : respond(200, capabilities)
    }
    return respond(200, reply)
  })
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const button = (name) => screen.queryByRole('button', { name })

async function ask() {
  render(<App />)
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Is Nashik safe?' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send' }))
  await screen.findAllByText(reply.text.slice(0, 8).trim(), { exact: false })
  await waitFor(() => expect(requests.some((url) => url.endsWith('/api/speech'))).toBe(true))
}

describe('read aloud', () => {
  it('makes audio only when asked, and never plays it by itself', async () => {
    await ask()
    const read = await screen.findByRole('button', { name: 'Read aloud' })
    expect(speak).not.toHaveBeenCalled()
    fireEvent.click(read)
    const audio = await screen.findByLabelText('The answer read aloud')
    expect(audio.getAttribute('src')).toBe('blob:answer')
    expect(audio.hasAttribute('autoplay')).toBe(false)
    expect(speak.mock.calls[0][0]).toEqual({ text: reply.text, language: 'en' })
  })

  it('reads only the translated line of a beta answer', async () => {
    reply = { type: 'answer', language: 'gu', text: 'અનુવાદ 45%.\nIn English 45%.' }
    await ask()
    fireEvent.click(await screen.findByRole('button', { name: 'Read aloud' }))
    await waitFor(() => expect(speak).toHaveBeenCalled())
    expect(speak.mock.calls[0][0]).toEqual({ text: 'અનુવાદ 45%.', language: 'gu' })
  })

  it.each([
    ['the server has no model', () => (capabilities = { languages: [] })],
    ['the language is not one it reads', () => (reply.language = 'mr')],
    ['the answer is too long', () => (reply.text = 'word '.repeat(200))],
    ['there is no answer', () => (reply.type = 'refuse')],
  ])('has no button when %s', async (_why, change) => {
    change()
    await ask()
    expect(button('Read aloud')).toBeNull()
  })

  it.each([
    [422, 'VALIDATION_ERROR', /may be too long/],
    [429, 'RATE_LIMITED', /Something else is being read/],
    [503, 'SPEECH_UNAVAILABLE', /not available right now/],
    [500, 'INTERNAL_ERROR', /could not be made/],
  ])('explains a %s reply', async (status, code, message) => {
    speak.mockImplementation(async () => respond(status, { error: { code } }))
    await ask()
    fireEvent.click(await screen.findByRole('button', { name: 'Read aloud' }))
    expect(await screen.findByText(message)).toBeTruthy()
    expect(button('Read aloud').disabled).toBe(false)
  })

  it('keeps only known shapes, and the sample mock cannot speak', async () => {
    capabilities = { languages: ['en', {}], max_chars: 'many' }
    expect(await getSpeech()).toEqual({ languages: ['en'], maxChars: 0 })
    const body = await (await mockFetch('http://localhost:8000/api/speech')).json()
    expect(body.languages).toEqual([])
  })
})
