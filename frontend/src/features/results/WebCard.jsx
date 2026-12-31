import { useI18n } from '../../shared/i18n/I18nContext.jsx'

// Words from a web search, shown under a refusal. Dashed and labelled so it is never
// mistaken for an answer from our data. Plain text only; links are already https.
export default function WebCard({ web, lang: answerLang }) {
  const { lang, t } = useI18n()
  return (
    <section className="space-y-2 rounded-md border-2 border-dashed border-ink-soft p-3 text-sm">
      <h3 lang={lang}>{t('webHeading')}</h3>
      <p lang={lang} className="font-semibold">
        {t('webNotice')}
      </p>
      <p lang={answerLang} className="whitespace-pre-wrap wrap-anywhere">
        {web.text}
      </p>
      {web.links.length > 0 && (
        <ul>
          {web.links.map((link, index) => (
            <li key={index}>
              <a
                href={link.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-11 items-center wrap-anywhere"
              >
                {link.title && link.title !== link.host ? `${link.title} (${link.host})` : link.host}
              </a>
            </li>
          ))}
        </ul>
      )}
      {web.ours && (
        <div className="border-t border-line pt-2">
          <p lang={lang} className="font-semibold">
            {t('webOurs')}
          </p>
          <p lang={answerLang} className="whitespace-pre-wrap wrap-anywhere">
            {web.ours}
          </p>
        </div>
      )}
    </section>
  )
}
