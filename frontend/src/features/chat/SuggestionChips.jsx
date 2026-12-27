export default function SuggestionChips({ items, label, onPick, disabled }) {
  if (items.length === 0) return null
  return (
    <ul aria-label={label} className="flex flex-col items-start gap-2">
      {items.map(({ text, lang }) => (
        <li key={text}>
          <button
            type="button"
            lang={lang}
            className="btn"
            disabled={disabled}
            onClick={() => onPick(text, lang)}
          >
            {text}
          </button>
        </li>
      ))}
    </ul>
  )
}
