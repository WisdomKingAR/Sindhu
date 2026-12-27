import { useI18n } from './i18n/I18nContext.jsx'

export default function Loading() {
  const { lang, t } = useI18n()
  return (
    <div lang={lang} className="space-y-2">
      <p className="text-ink-soft">{t('reading')}</p>
      <div aria-hidden="true" className="space-y-2">
        <div className="skeleton h-3 w-4/5" />
        <div className="skeleton h-3 w-3/5" />
      </div>
    </div>
  )
}
