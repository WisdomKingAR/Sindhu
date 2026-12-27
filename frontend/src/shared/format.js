// Latin digits in every language. Grouped in thousands (201,136.25), as the answer text is written.
const numbers = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 })

export const formatNumber = (value) => (Number.isFinite(value) ? numbers.format(value) : value)

export function httpsUrl(value) {
  try {
    const url = new URL(value)
    return url.protocol === 'https:' ? url.href : null
  } catch {
    return null
  }
}
