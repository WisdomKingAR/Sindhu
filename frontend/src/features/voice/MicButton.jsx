import { useEffect, useRef, useState } from 'react'
import { transcribe } from '../../shared/api/client.js'
import { MicIcon, StopIcon } from '../../shared/Icons.jsx'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import { BASE_ANSWER_LANGUAGES, BETA_ANSWER_LANGUAGES } from '../../shared/i18n/languages.js'
import { startRecording, toWav } from './recorder.js'

const NAMES = Object.fromEntries(
  [...BASE_ANSWER_LANGUAGES, ...BETA_ANSWER_LANGUAGES].map(({ code, name }) => [code, name]),
)

const NOTES = {
  VOICE_UNAVAILABLE: 'VOICE_UNAVAILABLE',
  RATE_LIMITED: 'RATE_LIMITED',
  VALIDATION_ERROR: 'voiceRejected',
}

// Speech goes into the text box for the person to correct. It is never sent from here.
// The parent gives this a key per language, so a change of language starts it afresh.
export default function MicButton({ language, beta, maxSeconds, onText }) {
  const { t } = useI18n()
  const [state, setState] = useState('idle') // idle, starting, recording, writing
  const [note, setNote] = useState(null)
  const recording = useRef(null)
  const timer = useRef(null)
  const alive = useRef(true)
  const name = beta ? `${NAMES[language]} (${t('beta')})` : NAMES[language]

  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
      clearTimeout(timer.current)
      recording.current?.cancel()
    }
  }, [])

  async function start() {
    setNote(null)
    setState('starting')
    try {
      const started = await startRecording()
      if (!alive.current) return started.cancel()
      recording.current = started
      setState('recording')
      timer.current = setTimeout(stop, maxSeconds * 1000)
    } catch (error) {
      if (!alive.current) return
      setState('idle')
      setNote(error?.name === 'NotAllowedError' ? 'micDenied' : 'micMissing')
    }
  }

  async function stop() {
    const current = recording.current
    if (!current) return
    recording.current = null
    clearTimeout(timer.current)
    setState('writing')
    let outcome
    try {
      const audio = await toWav(await current.stop(), maxSeconds)
      const text = await transcribe({ audio, language })
      if (!alive.current) return
      if (text) onText(text)
      outcome = text ? 'voiceCheck' : 'heardNothing'
    } catch (error) {
      outcome = NOTES[error.code] ?? 'voiceFailed'
    }
    if (!alive.current) return
    setNote(outcome)
    setState('idle')
  }

  const listening = state === 'recording'
  let status = note ? t(note, { seconds: maxSeconds }) : ''
  if (listening) status = t('recording', { seconds: maxSeconds })
  if (state === 'writing') status = t('writing')

  return (
    <>
      <button
        type="button"
        className="btn"
        aria-label={listening ? t('stop') : t('speakIn', { language: name })}
        disabled={state === 'starting' || state === 'writing'}
        onClick={listening ? stop : start}
      >
        {listening ? <StopIcon /> : <MicIcon />}
        <span aria-hidden="true">{listening ? t('stop') : name}</span>
      </button>
      {/* Always present, so that screen readers hear it change. */}
      <p role="status" className={status ? 'order-last basis-full text-sm text-ink-soft' : 'sr-only'}>
        {status}
      </p>
    </>
  )
}
