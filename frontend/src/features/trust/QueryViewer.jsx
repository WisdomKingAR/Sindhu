import { useI18n } from '../../shared/i18n/I18nContext.jsx'

function Block({ title, children }) {
  return (
    <div>
      <h4 className="text-sm font-semibold">{title}</h4>
      <pre
        tabIndex={0}
        lang="en"
        className="m-0 overflow-x-auto rounded-md border border-line bg-sheet p-3 font-code text-xs"
      >
        {children}
      </pre>
    </div>
  )
}

export default function QueryViewer({ query }) {
  const { lang, t } = useI18n()
  if (!query) return null
  return (
    <details lang={lang}>
      <summary className="min-h-11 py-2.5 text-deep">{t('showQuery')}</summary>
      <div className="space-y-3">
        <Block title={t('queryPlan')}>{JSON.stringify(query.plan, null, 2)}</Block>
        <Block title={t('querySql')}>{query.sql}</Block>
        <p className="text-sm text-ink-soft tabular-nums">
          {t('queryRows')}: {query.rowCount ?? t('not_computed')}
          <br />
          {t('queryId')}: {query.id}
        </p>
      </div>
    </details>
  )
}
