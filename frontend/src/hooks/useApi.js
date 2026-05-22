import { api } from '../lib/api'

/** Submit a new test job */
export async function submitTest({ url, pageScope = 'single', maxPages = 5, aiProvider = 'gemini' }) {
  const data = await api.post('/api/test/submit', {
    url,
    mode: 'agentic_complete',
    page_scope: pageScope,
    max_pages: maxPages,
    ai_provider: aiProvider,
  })
  return data
}

/** Poll job status */
export async function getJobStatus(jobId) {
  const data = await api.get(`/api/test/${jobId}/status`)
  return data
}

/** Get the full report for a completed job */
export async function getJobReport(jobId) {
  const data = await api.get(`/api/test/${jobId}/report`)
  // Backend wraps: { job_id, url, completed_at, report: { bugs_found, summary, ... } }
  // Unwrap and merge so the frontend gets a flat object with all fields
  if (data?.report && typeof data.report === 'object') {
    return {
      ...data.report,
      job_id: data.job_id ?? data.report.job_id,
      url_tested: data.url ?? data.report.url ?? data.report.url_tested,
      url: data.url ?? data.report.url,
      completed_at: data.completed_at ?? data.report.completed_at,
    }
  }
  return data
}

/** Get job history list */
export async function getHistory() {
  try {
    const data = await api.get('/api/tests')
    return Array.isArray(data) ? data : (data?.jobs ?? data?.items ?? [])
  } catch {
    return []
  }
}

/** Health check */
export async function checkHealth() {
  const data = await api.get('/api/health')
  return data
}

/* ── LocalStorage fallback history ── */
const LS_KEY = 'webspector_history'

export function getLocalHistory() {
  try {
    return JSON.parse(localStorage.getItem(LS_KEY) ?? '[]')
  } catch { return [] }
}

export function saveJobToHistory(job) {
  const list = getLocalHistory()
  // Update or prepend
  const idx = list.findIndex(j => j.id === job.id)
  if (idx >= 0) list[idx] = job
  else list.unshift(job)
  // Keep last 50
  localStorage.setItem(LS_KEY, JSON.stringify(list.slice(0, 50)))
}

/* ── Demo seed data ─────────────────────────────────────────────────────── */
// Seeds the history with realistic-looking demo jobs on first visit.
// These appear in History but link to /report/demo-* which shows a demo report.

const DEMO_KEY = 'webspector_demo_seeded_v2'

const DEMO_JOBS = [
  {
    id: 'demo-001',
    url: 'https://books.toscrape.com',
    status: 'COMPLETED',
    bugs_count: 11,
    pages_tested: 5,
    ai_provider: 'gemini',
    created_at: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(), // 2 hrs ago
    completed_at: new Date(Date.now() - 2 * 60 * 60 * 1000 + 4 * 60 * 1000).toISOString(),
    duration_seconds: 247,
  },
  {
    id: 'demo-002',
    url: 'https://quotes.toscrape.com',
    status: 'COMPLETED',
    bugs_count: 7,
    pages_tested: 3,
    ai_provider: 'claude',
    created_at: new Date(Date.now() - 5 * 60 * 60 * 1000).toISOString(),
    completed_at: new Date(Date.now() - 5 * 60 * 60 * 1000 + 3 * 60 * 1000).toISOString(),
    duration_seconds: 183,
  },
  {
    id: 'demo-003',
    url: 'https://example.com',
    status: 'COMPLETED',
    bugs_count: 3,
    pages_tested: 1,
    ai_provider: 'gemini',
    created_at: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(),
    completed_at: new Date(Date.now() - 24 * 60 * 60 * 1000 + 90 * 1000).toISOString(),
    duration_seconds: 90,
  },
]

export function seedDemoHistory() {
  if (localStorage.getItem(DEMO_KEY)) return
  const existing = getLocalHistory()
  const existingIds = new Set(existing.map(j => j.id))
  const toAdd = DEMO_JOBS.filter(j => !existingIds.has(j.id))
  if (toAdd.length) {
    localStorage.setItem(LS_KEY, JSON.stringify([...toAdd, ...existing].slice(0, 50)))
  }
  localStorage.setItem(DEMO_KEY, '1')
}
