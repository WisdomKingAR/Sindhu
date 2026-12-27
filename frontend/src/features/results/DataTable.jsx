import { findCategory } from '../../shared/categories.js'
import { formatNumber } from '../../shared/format.js'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import CategoryLabel from './CategoryLabel.jsx'

function Cell({ value }) {
  const { lang, t } = useI18n()
  if (value === null || value === undefined) return <span lang={lang}>{t('not_computed')}</span>
  if (findCategory(value)) return <CategoryLabel category={value} />
  return formatNumber(value)
}

export default function DataTable({ caption, rowHeader, rows, columns }) {
  const { lang, t } = useI18n()
  return (
    <div
      role="region"
      aria-label={caption}
      tabIndex={0}
      className="overflow-x-auto rounded-md border border-line bg-sheet"
    >
      <table className="w-full border-collapse text-left text-sm tabular-nums">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-edge">
            <th scope="col" className="px-3 py-2 font-semibold">
              {rowHeader || <span lang={lang}>{t('item')}</span>}
            </th>
            {columns.map((column, index) => (
              <th key={index} scope="col" className="px-3 py-2 font-semibold">
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((label, row) => (
            <tr key={row} className="border-b border-line last:border-0">
              <th scope="row" className="px-3 py-2 font-normal">
                {/* Labels stay as sent: a year must not become 2,025. */}
                {label}
              </th>
              {columns.map((column, index) => (
                <td key={index} className="px-3 py-2">
                  <Cell value={column.values[row]} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
