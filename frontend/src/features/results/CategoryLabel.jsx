import { findCategory } from '../../shared/categories.js'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'

// Colour is never the only signal: the name is always next to it.
export default function CategoryLabel({ category }) {
  const { lang, t } = useI18n()
  const swatch = findCategory(category)?.swatch ?? 'bg-saline'
  return (
    <span lang={lang} className="inline-flex items-center gap-1.5">
      <span aria-hidden="true" className={`size-3 shrink-0 rounded-xs ${swatch}`} />
      {t(category)}
    </span>
  )
}
