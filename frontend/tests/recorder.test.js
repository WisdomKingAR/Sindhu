import { afterEach, describe, expect, it, vi } from 'vitest'
import { canRecord, startRecording } from '../src/features/voice/recorder.js'

const track = { stop: vi.fn() }
const stream = { getTracks: () => [track] }

class FakeRecorder {
  state = 'inactive'
  mimeType = 'audio/webm'
  start() {
    this.state = 'recording'
  }
  stop() {
    this.state = 'inactive'
    this.ondataavailable({ data: new Blob(['abc']) })
    this.onstop?.()
  }
}

function stubBrowser(Recorder = FakeRecorder) {
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: vi.fn(async () => stream) } })
  vi.stubGlobal('MediaRecorder', Recorder)
  vi.stubGlobal('AudioContext', class {})
  vi.stubGlobal('OfflineAudioContext', class {})
}

afterEach(() => {
  vi.unstubAllGlobals()
  track.stop.mockClear()
})

describe('recording', () => {
  it('needs a microphone, a recorder and Web Audio', () => {
    expect(canRecord()).toBe(false)
    stubBrowser()
    expect(canRecord()).toBe(true)
  })

  it('gives back the recording and releases the microphone', async () => {
    stubBrowser()
    const recording = await startRecording()
    const blob = await recording.stop()
    expect([blob.size, blob.type]).toEqual([3, 'audio/webm'])
    expect(track.stop).toHaveBeenCalled()
  })

  it('releases the microphone when cancelled, twice without harm', async () => {
    stubBrowser()
    const recording = await startRecording()
    recording.cancel()
    recording.cancel()
    expect(track.stop).toHaveBeenCalled()
  })

  it('releases the microphone when the recorder cannot be made', async () => {
    stubBrowser(
      class {
        constructor() {
          throw new Error('unsupported')
        }
      },
    )
    await expect(startRecording()).rejects.toThrow('unsupported')
    expect(track.stop).toHaveBeenCalled()
  })
})
