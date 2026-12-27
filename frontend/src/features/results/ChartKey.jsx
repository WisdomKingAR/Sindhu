import { CATEGORIES } from '../../shared/categories.js'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import CategoryLabel from './CategoryLabel.jsx'

// The empty result side: the key you need to read the groundwater charts.
export default function ChartKey({ waiting }) {
  const { lang, t } = useI18n()
  return (
    <div lang={lang} className="space-y-4">
      <div className="space-y-1">
        <h2 className="text-xl">{t('emptyTitle')}</h2>
        <p className="max-w-[60ch] text-ink-soft">{t('emptyBody')}</p>
      </div>
      {waiting && <div aria-hidden="true" className="skeleton h-40 w-full" />}
      <div className="neatline max-w-md">
        <h3 className="mb-2">{t('keyTitle')}</h3>
        <dl>
          {CATEGORIES.map((category) => (
            <div key={category.key} className="flex justify-between gap-4 border-t border-line py-2">
              <dt>
                <CategoryLabel category={category.key} />
              </dt>
              <dd className="m-0 text-right text-ink-soft tabular-nums">{t(category.range)}</dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  )
}
