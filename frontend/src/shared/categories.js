// Category rules from docs/02 section 7.
export const CATEGORIES = [
  { key: 'safe', swatch: 'bg-safe', colorVar: '--color-safe', range: 'safeRange' },
  { key: 'semi_critical', swatch: 'bg-semi', colorVar: '--color-semi', range: 'semiRange' },
  { key: 'critical', swatch: 'bg-critical', colorVar: '--color-critical', range: 'criticalRange' },
  { key: 'over_exploited', swatch: 'bg-over', colorVar: '--color-over', range: 'overRange' },
  { key: 'saline', swatch: 'bg-saline', colorVar: '--color-saline', range: 'salineRange' },
]

export const findCategory = (key) => CATEGORIES.find((category) => category.key === key)

// A chart is a stage-of-extraction chart when it carries exactly these lines.
export const isStageScale = (thresholds) => thresholds.join() === '70,90,100'

export function categoryForStage(value) {
  if (!Number.isFinite(value)) return 'not_computed'
  if (value <= 70) return 'safe'
  if (value <= 90) return 'semi_critical'
  if (value <= 100) return 'critical'
  return 'over_exploited'
}
