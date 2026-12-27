import { httpsUrl } from '../../shared/format.js'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'

function Source({ source }) {
  const { lang, t } = useI18n()
  const url = httpsUrl(source.url)
  return (
    <li className="space-y-0.5 border-t border-line pt-2">
      <p lang="en" className="wrap-anywhere">
        {source.title}
      </p>
      <dl lang={lang} className="flex flex-wrap gap-x-6 text-sm text-ink-soft">
        <div className="flex gap-1.5">
          <dt>{t('period')}:</dt>
          <dd lang="en" className="m-0">{source.period}</dd>
        </div>
        <div className="flex gap-1.5">
          <dt>{t('retrieved')}:</dt>
          <dd className="m-0 tabular-nums">{source.retrievedOn}</dd>
        </div>
      </dl>
      {url ? (
        <a
          lang={lang}
          href={url}
          target="_blank"
          rel="noopener noreferrer"
          aria-label={`${t('openSource')}: ${source.title}`}
          className="inline-flex min-h-11 items-center text-sm"
        >
          {t('openSource')}
        </a>
      ) : (
        <p lang={lang} className="text-sm text-over">
          {t('unsafeLink')}
        </p>
      )}
    </li>
  )
}

export default function SourceDrawer({ sources }) {
  const { lang, t } = useI18n()
  return (
    <section className="space-y-2">
      <h3 lang={lang}>{t('sources')}</h3>
      {sources.length === 0 ? (
        <p lang={lang} className="text-sm text-ink-soft">
          {t('noSources')}
        </p>
      ) : (
        <ul className="space-y-2">
          {sources.map((source, index) => (
            <Source key={`${index}-${source.url}`} source={source} />
          ))}
        </ul>
      )}
    </section>
  )
}
