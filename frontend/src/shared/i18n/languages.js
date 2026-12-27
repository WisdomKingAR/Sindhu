export const UI_LANGUAGES = [
  { code: 'en', label: 'EN', name: 'English' },
  { code: 'hi', label: 'हिंदी', name: 'हिंदी' },
  { code: 'mr', label: 'मराठी', name: 'मराठी' },
]

// Always offered. Claimed, measured languages only (docs/00).
export const BASE_ANSWER_LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'hi', name: 'हिंदी' },
  { code: 'mr', name: 'मराठी' },
]

// Offered only when /api/catalog lists them.
export const BETA_ANSWER_LANGUAGES = [
  { code: 'gu', name: 'ગુજરાતી', font: () => import('@fontsource/noto-sans-gujarati/400.css') },
  { code: 'kn', name: 'ಕನ್ನಡ', font: () => import('@fontsource/noto-sans-kannada/400.css') },
  { code: 'kok', name: 'कोंकणी' },
  { code: 'ml', name: 'മലയാളം', font: () => import('@fontsource/noto-sans-malayalam/400.css') },
]

// Fonts for Gujarati, Kannada and Malayalam are fetched only when that language is on screen.
export function loadFontFor(code) {
  BETA_ANSWER_LANGUAGES.find((language) => language.code === code)?.font?.()
}
