import { NoteIcon } from '../../shared/Icons.jsx'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'

export default function Warnings({ items, lang: answerLang }) {
  const { lang, t } = useI18n()
  if (items.length === 0) return null
  return (
    <div className="flex gap-2 rounded-md bg-shallow-wash p-3 text-sm">
      <span className="text-deep">
        <NoteIcon />
      </span>
      <ul aria-label={t('warnings')} lang={lang} className="space-y-1">
        {items.map((warning, index) => (
          <li key={index} lang={answerLang}>
            {warning}
          </li>
        ))}
      </ul>
    </div>
  )
}
