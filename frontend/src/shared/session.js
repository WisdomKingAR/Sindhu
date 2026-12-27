const KEY = 'sindhu.session'

// randomUUID needs https or localhost; phones testing over a LAN address need the fallback.
function uuid() {
  if (crypto.randomUUID) return crypto.randomUUID()
  return '10000000-1000-4000-8000-100000000000'.replace(/[018]/g, (digit) =>
    (digit ^ (crypto.getRandomValues(new Uint8Array(1))[0] & (15 >> (digit / 4)))).toString(16),
  )
}

export function getSessionId() {
  let id = sessionStorage.getItem(KEY)
  if (!id) {
    id = uuid()
    sessionStorage.setItem(KEY, id)
  }
  return id
}
