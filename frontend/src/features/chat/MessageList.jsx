import { useEffect } from 'react'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import SuggestionChips from './SuggestionChips.jsx'
import Turn from './Turn.jsx'

const EXAMPLE_LANGS = {
  en: ['en', 'en', 'mr'],
  hi: ['hi', 'hi', 'mr'],
  mr: ['mr', 'mr', 'mr'],
}

// What a screen reader should hear about the newest turn.
function Announcer({ turn }) {
  const { lang, t } = useI18n()
  let message = ''
  let messageLang = lang
  if (turn?.status === 'loading') message = t('reading')
  if (turn?.status === 'error') message = t(turn.error)
  if (turn?.status === 'done') {
    message = turn.response.text
    messageLang = turn.response.language
  }
  return (
    <p className="sr-only" aria-live="polite" lang={messageLang}>
      {message}
    </p>
  )
}

export default function MessageList({ chat, isWide, onPick, reader }) {
  const { lang, t } = useI18n()
  const { turns, selectedId, pending, select, retry } = chat
  const latest = turns.at(-1)

  // Bring the newest question to the top when it is asked and again when it is answered.
  useEffect(() => {
    if (!latest) return
    const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    document
      .getElementById(latest.id)
      ?.scrollIntoView?.({ block: 'start', behavior: still ? 'auto' : 'smooth' })
  }, [latest?.id, latest?.status])

  return (
    <div className="flex-1 px-4 py-4 md:min-h-0 md:overflow-y-auto">
      {turns.length === 0 ? (
        <div lang={lang} className="space-y-4">
          <div className="space-y-1">
            <h2 className="text-xl">{t('introTitle')}</h2>
            <p className="max-w-[60ch] text-ink-soft">{t('introBody')}</p>
          </div>
          <SuggestionChips
            label={t('examplesLabel')}
            items={t('examples').map((text, index) => ({ text, lang: EXAMPLE_LANGS[lang][index] }))}
            onPick={onPick}
            disabled={pending}
          />
        </div>
      ) : (
        <>
          <h2 lang={lang} className="sr-only">
            {t('conversation')}
          </h2>
          <ol className="space-y-6">
          {turns.map((turn) => (
            <Turn
              key={turn.id}
              turn={turn}
              isWide={isWide}
              selected={turn.id === selectedId}
              pending={pending}
              onSelect={select}
              onPick={onPick}
              onRetry={retry}
              reader={reader}
            />
          ))}
          </ol>
        </>
      )}
      <Announcer turn={latest} />
    </div>
  )
}
