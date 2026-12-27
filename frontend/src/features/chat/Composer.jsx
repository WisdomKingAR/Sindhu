import { useState } from 'react'
import { SendIcon } from '../../shared/Icons.jsx'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import MicButton from '../voice/MicButton.jsx'
import { MAX_LENGTH } from './useChat.js'

export default function Composer({ onSend, pending, inputRef, speech }) {
  const { lang, t } = useI18n()
  const [draft, setDraft] = useState('')

  async function submit() {
    const text = draft.trim()
    if (!text || pending) return
    setDraft('')
    const sent = await onSend(text)
    // Give the words back if the question did not get through.
    if (!sent) setDraft((current) => current || text)
  }

  // What was heard goes after what was typed. The person reads it before sending.
  function addSpoken(text) {
    setDraft((current) => `${current} ${text}`.trim().slice(0, MAX_LENGTH))
    inputRef.current?.focus()
  }

  function onKeyDown(event) {
    // While an input method is composing (Devanagari and others), Enter picks a word.
    if (event.key !== 'Enter' || event.shiftKey) return
    if (event.nativeEvent.isComposing || event.keyCode === 229) return
    event.preventDefault()
    submit()
  }

  return (
    <form
      lang={lang}
      className="border-t border-line bg-paper px-4 pt-3 pb-3"
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      <label htmlFor="question" className="sr-only">
        {t('askLabel')}
      </label>
      <div className="flex flex-wrap items-end gap-2">
        <textarea
          id="question"
          ref={inputRef}
          rows={2}
          maxLength={MAX_LENGTH}
          value={draft}
          placeholder={t('placeholder')}
          aria-describedby="question-hint"
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={onKeyDown}
          className="min-h-11 min-w-0 flex-1 resize-none rounded-md border border-edge bg-sheet px-3 py-2 placeholder:text-ink-soft"
        />
        {speech && <MicButton key={speech.language} {...speech} onText={addSpoken} />}
        <button type="submit" className="btn btn-primary" disabled={pending || !draft.trim()}>
          {t('send')}
          <SendIcon />
        </button>
      </div>
      <div className="mt-1 flex justify-between gap-4 text-xs text-ink-soft">
        <p id="question-hint">{t('composerHint')}</p>
        {draft.length > MAX_LENGTH * 0.8 && (
          <p className="shrink-0 tabular-nums">
            {t('characters', { used: draft.length, max: MAX_LENGTH })}
          </p>
        )}
      </div>
    </form>
  )
}
