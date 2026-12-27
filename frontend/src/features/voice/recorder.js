// Record from the microphone and turn it into the one format the server takes:
// 16 kHz, mono, 16-bit WAV. The browser does the conversion, so no ffmpeg is needed.

export const SAMPLE_RATE = 16_000

// Not offered on a page served over plain http from another machine.
export const canRecord = () =>
  Boolean(
    navigator.mediaDevices?.getUserMedia &&
      globalThis.MediaRecorder &&
      globalThis.AudioContext &&
      globalThis.OfflineAudioContext,
  )

export async function startRecording() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  // Releasing the tracks turns the browser's recording light off.
  const release = () => stream.getTracks().forEach((track) => track.stop())
  try {
    const recorder = new MediaRecorder(stream)
    const chunks = []
    recorder.ondataavailable = (event) => chunks.push(event.data)
    recorder.start()
    return {
      stop: () =>
        new Promise((resolve) => {
          recorder.onstop = () => {
            release()
            resolve(new Blob(chunks, { type: recorder.mimeType }))
          }
          recorder.stop()
        }),
      cancel: () => {
        if (recorder.state !== 'inactive') recorder.stop()
        release()
      },
    }
  } catch (error) {
    release()
    throw error
  }
}

export function encodeWav(samples) {
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2))
  const text = (at, value) => [...value].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)))
  text(0, 'RIFF')
  view.setUint32(4, 36 + samples.length * 2, true)
  text(8, 'WAVE')
  text(12, 'fmt ')
  view.setUint32(16, 16, true) // size of the format block
  view.setUint16(20, 1, true) // PCM
  view.setUint16(22, 1, true) // one channel
  view.setUint32(24, SAMPLE_RATE, true)
  view.setUint32(28, SAMPLE_RATE * 2, true) // bytes a second
  view.setUint16(32, 2, true) // bytes a sample
  view.setUint16(34, 16, true)
  text(36, 'data')
  view.setUint32(40, samples.length * 2, true)
  samples.forEach((sample, i) => {
    const clipped = Math.max(-1, Math.min(1, sample))
    view.setInt16(44 + i * 2, clipped < 0 ? clipped * 0x8000 : clipped * 0x7fff, true)
  })
  return new Blob([view], { type: 'audio/wav' })
}

// Whatever the browser recorded, resampled and mixed down, and never longer than allowed.
export async function toWav(recording, maxSeconds) {
  const context = new AudioContext()
  let decoded
  try {
    decoded = await context.decodeAudioData(await recording.arrayBuffer())
  } finally {
    await context.close()
  }
  const length = Math.max(1, Math.min(Math.ceil(decoded.duration * SAMPLE_RATE), maxSeconds * SAMPLE_RATE))
  const offline = new OfflineAudioContext(1, length, SAMPLE_RATE)
  const source = offline.createBufferSource()
  source.buffer = decoded
  source.connect(offline.destination)
  source.start()
  const rendered = await offline.startRendering()
  return encodeWav(rendered.getChannelData(0))
}
