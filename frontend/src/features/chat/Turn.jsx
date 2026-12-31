import ErrorState from '../../shared/ErrorState.jsx'
import Loading from '../../shared/Loading.jsx'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import ResultPanel from '../results/ResultPanel.jsx'
import WebCard from '../results/WebCard.jsx'
import PlayButton, { textToRead } from '../voice/PlayButton.jsx'
import Warnings from '../trust/Warnings.jsx'
import SuggestionChips from './SuggestionChips.jsx'

// One question and its reply. On narrow screens the result sits right under it.
export default function Turn(props) {
  const { turn, isWide, selected, pending, onSelect, onPick, onRetry, reader } = props
  const { lang, t } = useI18n()
  const { response, status } = turn
  const spoken = response?.type === 'answer' ? textToRead(response) : ''
  const readable =
    reader?.languages.includes(response?.language) &&
    spoken.length > 0 &&
    spoken.length <= reader.maxChars

  return (
    <li id={turn.id} className="scroll-mt-4 space-y-3">
      <div className="ml-6 rounded-md bg-shallow-wash px-3 py-2">
        <p className="sr-only" lang={lang}>
          {t('you')}
        </p>
        <p lang={turn.questionLang ?? undefined} className="whitespace-pre-wrap wrap-anywhere">
          {turn.question}
        </p>
      </div>

      {status === 'loading' && <Loading />}
      {status === 'error' && (
        <ErrorState code={turn.error} disabled={pending} onRetry={() => onRetry(turn)} />
      )}

      {status === 'done' && (
        <div className="space-y-3">
          <p lang={response.language} className="whitespace-pre-wrap wrap-anywhere">
            {response.text}
          </p>

          {response.web && <WebCard web={response.web} lang={response.language} />}

          {readable && <PlayButton text={spoken} language={response.language} />}

          {response.type !== 'answer' && (
            <Warnings items={response.warnings} lang={response.language} />
          )}

          <SuggestionChips
            items={response.suggestions.map((text) => ({ text, lang: response.language }))}
            onPick={onPick}
            disabled={pending}
          />

          {response.type === 'answer' &&
            (isWide ? (
              <button
                type="button"
                lang={lang}
                className="btn text-sm aria-pressed:border-deep aria-pressed:bg-shallow"
                aria-pressed={selected}
                onClick={() => onSelect(turn.id)}
              >
                {t('showResult')}
              </button>
            ) : (
              <ResultPanel response={response} />
            ))}
        </div>
      )}
    </li>
  )
}
