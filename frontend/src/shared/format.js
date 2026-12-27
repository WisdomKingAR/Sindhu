// Latin digits in every language, to match the source reports.
const numbers = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })

export const formatNumber = (value) => (Number.isFinite(value) ? numbers.format(value) : value)

export function httpsUrl(value) {
  try {
    const url = new URL(value)
    return url.protocol === 'https:' ? url.href : null
  } catch {
    return null
  }
}
