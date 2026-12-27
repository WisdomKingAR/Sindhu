import { NoteIcon, RetryIcon } from './Icons.jsx'
import { useI18n } from './i18n/I18nContext.jsx'
import { STRINGS } from './i18n/strings.js'

export default function ErrorState({ code, onRetry, disabled }) {
  const { lang, t } = useI18n()
  const known = code in STRINGS.en ? code : 'INTERNAL_ERROR'
  return (
    <div lang={lang} className="space-y-2">
      <p className="flex gap-2 text-over">
        <span className="mt-0.5">
          <NoteIcon />
        </span>
        <span>{t(known)}</span>
      </p>
      <button type="button" className="btn" onClick={onRetry} disabled={disabled}>
        <RetryIcon />
        {t('retry')}
      </button>
    </div>
  )
}
