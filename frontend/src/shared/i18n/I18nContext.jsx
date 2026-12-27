import { createContext, useContext, useMemo } from 'react'
import { STRINGS } from './strings.js'

export function translate(lang, key, values = {}) {
  const template = STRINGS[lang]?.[key] ?? STRINGS.en[key] ?? key
  if (typeof template !== 'string') return template
  return template.replace(/\{(\w+)\}/g, (match, name) => (name in values ? values[name] : match))
}

const I18nContext = createContext(null)

export function I18nProvider({ lang, children }) {
  const value = useMemo(() => ({ lang, t: (key, values) => translate(lang, key, values) }), [lang])
  return <I18nContext value={value}>{children}</I18nContext>
}

export const useI18n = () => useContext(I18nContext)
