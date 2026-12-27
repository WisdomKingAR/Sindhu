import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import QueryViewer from '../trust/QueryViewer.jsx'
import SourceDrawer from '../trust/SourceDrawer.jsx'
import Warnings from '../trust/Warnings.jsx'
import ChartPanel from './ChartPanel.jsx'

// Everything that backs one answer: chart, warnings, sources and the query.
export default function ResultPanel({ response }) {
  const { lang, t } = useI18n()
  return (
    <div className="min-w-0 space-y-5">
      {response.chart ? (
        <div lang={response.language}>
          <ChartPanel chart={response.chart} />
        </div>
      ) : (
        <p lang={lang} className="text-ink-soft">
          {t('noChart')}
        </p>
      )}
      <Warnings items={response.warnings} lang={response.language} />
      <SourceDrawer sources={response.sources} />
      <QueryViewer query={response.query} />
    </div>
  )
}
