import { useEffect, useRef, useState } from 'react'
import { speak } from '../../shared/api/client.js'
import { SpeakerIcon } from '../../shared/Icons.jsx'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import { BETA_ANSWER_LANGUAGES } from '../../shared/i18n/languages.js'

const NOTES = {
  VALIDATION_ERROR: 'speechRejected',
  RATE_LIMITED: 'speechBusy',
  SPEECH_UNAVAILABLE: 'SPEECH_UNAVAILABLE',
}

// A beta answer is the translation with the English under it: only the first is read.
export function textToRead({ text, language }) {
  const beta = BETA_ANSWER_LANGUAGES.some((l) => l.code === language)
  return beta ? text.split('\n')[0] : text
}

// The audio is made only when asked for, and the person presses play. It lives in
// this tab's memory until the answer is gone.
export default function PlayButton({ text, language }) {
  const { lang, t } = useI18n()
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState(null)
  const [url, setUrl] = useState(null)
  const alive = useRef(true)

  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  useEffect(() => {
    if (url) return () => URL.revokeObjectURL(url)
  }, [url])

  async function make() {
    setNote(null)
    setBusy(true)
    try {
      const audio = await speak({ text, language })
      if (alive.current) setUrl(URL.createObjectURL(audio))
    } catch (error) {
      if (alive.current) setNote(NOTES[error.code] ?? 'speechFailed')
    }
    if (alive.current) setBusy(false)
  }

  let status = note ? t(note) : ''
  if (busy) status = t('makingAudio')
  if (url) status = t('audioReady')

  return (
    <div lang={lang} className="space-y-2">
      {url ? (
        <audio controls src={url} aria-label={t('audioLabel')} className="w-full" />
      ) : (
        <button type="button" className="btn text-sm" disabled={busy} onClick={make}>
          <SpeakerIcon />
          {t('readAloud')}
        </button>
      )}
      <p role="status" className={status ? 'text-sm text-ink-soft' : 'sr-only'}>
        {status}
      </p>
    </div>
  )
}
