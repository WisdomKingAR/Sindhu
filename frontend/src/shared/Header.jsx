import { useI18n } from './i18n/I18nContext.jsx'
import { BASE_ANSWER_LANGUAGES, BETA_ANSWER_LANGUAGES, UI_LANGUAGES } from './i18n/languages.js'

export default function Header({ onUiLang, answerLang, onAnswerLang, betaCodes }) {
  const { lang, t } = useI18n()
  const beta = BETA_ANSWER_LANGUAGES.filter((language) => betaCodes.includes(language.code))

  return (
    <header className="border-b border-line bg-sheet">
      <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 py-3">
        <div lang={lang} className="flex items-center gap-3">
          <span aria-hidden="true" className="size-11 shrink-0 bg-[url(/favicon.svg)] bg-contain" />
          <div>
            <h1 className="text-2xl text-deep">Sindhu</h1>
            <p className="text-sm text-ink-soft">{t('tagline')}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
          <div role="group" aria-label={t('interfaceLanguage')} className="flex">
            {UI_LANGUAGES.map((language) => (
              <button
                key={language.code}
                type="button"
                lang={language.code}
                aria-label={language.name}
                aria-pressed={lang === language.code}
                onClick={() => onUiLang(language.code)}
                className="min-h-11 min-w-11 border border-edge px-3 -ml-px first:ml-0 first:rounded-l-md last:rounded-r-md hover:bg-shallow-wash aria-pressed:bg-deep aria-pressed:font-semibold aria-pressed:text-sheet"
              >
                {language.label}
              </button>
            ))}
          </div>

          <label className="flex items-center gap-2 text-sm">
            <span lang={lang}>{t('answerIn')}</span>
            <select
              className="btn text-base"
              value={answerLang}
              onChange={(event) => onAnswerLang(event.target.value)}
            >
              <option value="auto" lang={lang}>
                {t('auto')}
              </option>
              {BASE_ANSWER_LANGUAGES.map((language) => (
                <option key={language.code} value={language.code} lang={language.code}>
                  {language.name}
                </option>
              ))}
              {beta.map((language) => (
                <option key={language.code} value={language.code} lang={language.code}>
                  {language.name} ({t('beta')})
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>
    </header>
  )
}
