/** Ensure ISO string is treated as UTC if lacking timezone */
function ensureUTC(iso) {
  if (!iso) return iso;
  return (!iso.endsWith('Z') && !iso.match(/[+-]\d{2}:\d{2}$/)) ? iso + 'Z' : iso;
}

/** Format ISO timestamp to readable string */
export function formatDate(iso) {
  if (!iso) return '—'
  return new Date(ensureUTC(iso)).toLocaleString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  })
}

/** Format ISO timestamp as "Apr 18, 2026 · 4:34 PM" */
export function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(ensureUTC(iso))
  const date = d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
  const time = d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
  return `${date} · ${time}`
}

/** Format duration in seconds to readable string */
export function formatDuration(seconds) {
  if (!seconds && seconds !== 0) return '—'
  if (seconds < 60) return `${Math.round(seconds)}s`
  const m = Math.floor(seconds / 60)
  const s = Math.round(seconds % 60)
  return `${m}m ${s}s`
}

/** Truncate URL for display */
export function truncateUrl(url, max = 40) {
  if (!url) return ''
  try {
    const u = new URL(url)
    const path = u.hostname + u.pathname
    return path.length > max ? path.slice(0, max) + '…' : path
  } catch {
    return url.length > max ? url.slice(0, max) + '…' : url
  }
}

/** Get hostname from URL */
export function getHostname(url) {
  if (!url) return ''
  try { return new URL(url).hostname } catch { return url }
}

/** Capitalize first letter */
export function capitalize(str) {
  if (!str) return ''
  return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase()
}

/** Get favicon URL for a given site URL */
export function getFaviconUrl(url) {
  try {
    const u = new URL(url)
    return `https://www.google.com/s2/favicons?domain=${u.hostname}&sz=32`
  } catch { return null }
}
