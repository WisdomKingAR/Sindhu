import { useEffect, useRef, useState } from 'react'
import Composer from './features/chat/Composer.jsx'
import MessageList from './features/chat/MessageList.jsx'
import { useChat } from './features/chat/useChat.js'
import ChartKey from './features/results/ChartKey.jsx'
import ResultPanel from './features/results/ResultPanel.jsx'
import { canRecord } from './features/voice/recorder.js'
import Header from './shared/Header.jsx'
import { getCatalog, getSpeech, getVoice, USE_MOCK } from './shared/api/client.js'
import { useMediaQuery, useStoredState } from './shared/hooks.js'
import { I18nProvider, translate } from './shared/i18n/I18nContext.jsx'
import { BETA_ANSWER_LANGUAGES, loadFontFor } from './shared/i18n/languages.js'

const UI_CODES = ['en', 'hi', 'mr']
const ANSWER_CODES = ['auto', ...UI_CODES, ...BETA_ANSWER_LANGUAGES.map((l) => l.code)]

export default function App() {
  const [uiLang, setUiLang] = useStoredState('sindhu.ui', 'en', UI_CODES)
  const [savedAnswer, setAnswerLang] = useStoredState('sindhu.answer', 'auto', ANSWER_CODES)
  const [betaCodes, setBetaCodes] = useState([])
  const [voice, setVoice] = useState(null)
  const [reader, setReader] = useState(null) // what the server can read aloud
  // A saved beta choice counts only while the catalog still offers it.
  const answerLang = ['auto', ...UI_CODES, ...betaCodes].includes(savedAnswer) ? savedAnswer : 'auto'
  // The speech model needs to be told the language. It is the answer language, or the
  // screen language when that is Auto. There is no microphone for any other.
  const spoken = answerLang === 'auto' ? uiLang : answerLang
  const spokenBeta = voice?.betaLanguages.includes(spoken) ?? false
  const speech =
    spokenBeta || voice?.languages.includes(spoken)
      ? { language: spoken, beta: spokenBeta, maxSeconds: voice.maxSeconds }
      : null
  const isWide = useMediaQuery('(min-width: 768px)')
  const chat = useChat(answerLang)
  const inputRef = useRef(null)
  const t = (key) => translate(uiLang, key)

  useEffect(() => {
    document.documentElement.lang = uiLang
  }, [uiLang])

  useEffect(() => {
    let live = true
    getCatalog()
      .then(({ languages }) => {
        if (!live) return
        const offered = BETA_ANSWER_LANGUAGES.map((l) => l.code).filter((c) => languages.includes(c))
        offered.forEach(loadFontFor)
        setBetaCodes(offered)
      })
      // Without a catalog the menu keeps the four languages that are always offered.
      .catch(() => {})
    return () => {
      live = false
    }
  }, [])

  useEffect(() => {
    if (!canRecord()) return
    let live = true
    getVoice()
      .then((found) => live && setVoice(found))
      // No answer means no microphone. Typing still works.
      .catch(() => {})
    return () => {
      live = false
    }
  }, [])

  useEffect(() => {
    let live = true
    getSpeech()
      .then((found) => live && setReader(found))
      // No answer means no read aloud button.
      .catch(() => {})
    return () => {
      live = false
    }
  }, [])

  function pick(text, lang) {
    if (isWide) inputRef.current?.focus()
    chat.send(text, lang)
  }

  const selected = chat.turns.find((turn) => turn.id === chat.selectedId)
  const latest = chat.turns.at(-1)
  const waiting = latest?.status === 'loading'
  // The newest question gave no result of its own, so the one on show is from before.
  const latestHasNone =
    latest?.status === 'error' || (latest?.status === 'done' && latest.response.type !== 'answer')
  const earlier = latestHasNone && selected?.id !== latest.id

  return (
    <I18nProvider lang={uiLang}>
      <div className="flex min-h-dvh flex-col md:h-dvh">
        <Header
          onUiLang={setUiLang}
          answerLang={answerLang}
          onAnswerLang={setAnswerLang}
          betaCodes={betaCodes}
        />
        {USE_MOCK && (
          <p lang={uiLang} className="border-b border-line bg-shallow px-4 py-1.5 text-center text-sm">
            {t('mockBanner')}
          </p>
        )}

        <main className="mx-auto flex w-full max-w-[1200px] flex-1 flex-col md:grid md:min-h-0 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] md:grid-rows-[minmax(0,1fr)]">
          <section
            aria-label={t('conversation')}
            className="flex min-w-0 flex-1 flex-col md:min-h-0 md:border-r md:border-line"
          >
            <MessageList chat={chat} isWide={isWide} onPick={pick} reader={reader} />
            <div className="sticky bottom-0 md:static">
              <Composer onSend={chat.send} pending={chat.pending} inputRef={inputRef} speech={speech} />
            </div>
          </section>

          {isWide && (
            <section aria-label={t('resultRegion')} className="min-w-0 overflow-y-auto px-6 py-5">
              {selected?.response ? (
                <>
                  {earlier && (
                    <p lang={uiLang} className="mb-2 text-sm font-semibold text-ink-soft">
                      {t('earlierResult')}
                    </p>
                  )}
                  <h2 lang={selected.questionLang ?? undefined} className="mb-4 text-xl wrap-anywhere">
                    {selected.question}
                  </h2>
                  {waiting && <div aria-hidden="true" className="skeleton mb-3 h-1 w-full" />}
                  <ResultPanel key={selected.id} response={selected.response} />
                </>
              ) : (
                <ChartKey waiting={waiting} />
              )}
            </section>
          )}
        </main>
      </div>
    </I18nProvider>
  )
}
