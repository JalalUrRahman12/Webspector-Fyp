import React, { useEffect, useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { gsap } from 'gsap'
import {
  LayoutDashboard, Bug, Clock, Globe, ArrowRight,
  Plus, Zap, Shield, Activity, CheckCircle, AlertCircle, Cpu,
  TrendingUp, Sparkles, ChevronRight
} from 'lucide-react'
import { GlassCard, StatusBadge, EmptyState, Spinner } from '../components/ui/GlassCard'
import { getHistory } from '../hooks/useApi'
import { formatDate, truncateUrl, formatDateTime } from '../utils/formatters'
import { useActiveJob } from '../context/ActiveJobContext'
import { checkHealth } from '../hooks/useApi'

// ─── Animated Stat Card ─────────────────────────────────────────────────────
function StatCard({ label, value, icon: Icon, color = '#6366F1', sub, loading }) {
  const numRef = useRef(null)

  useEffect(() => {
    if (loading || typeof value !== 'number' || !numRef.current) return
    const el = numRef.current
    const start = performance.now()
    const duration = 900
    const step = (now) => {
      const t = Math.min((now - start) / duration, 1)
      const ease = 1 - Math.pow(1 - t, 3)
      el.textContent = Math.round(value * ease)
      if (t < 1) requestAnimationFrame(step)
      else el.textContent = value
    }
    requestAnimationFrame(step)
  }, [value, loading])

  return (
    <div
      className="glass p-5 flex flex-col gap-3 relative overflow-hidden group hover:border-opacity-60 transition-all duration-200"
      style={{ borderColor: `${color}20` }}
    >
      {/* Subtle background glow */}
      <div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none"
        style={{ background: `radial-gradient(ellipse 80% 80% at 50% 100%, ${color}08, transparent)` }}
      />

      <div className="flex items-center justify-between relative z-10">
        <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">{label}</p>
        <div
          className="w-8 h-8 rounded-lg flex items-center justify-center"
          style={{ background: `${color}15`, border: `1px solid ${color}25` }}
        >
          <Icon size={14} style={{ color }} />
        </div>
      </div>

      <div className="relative z-10">
        {loading ? (
          <div className="h-8 w-16 rounded-lg animate-pulse" style={{ background: 'rgba(255,255,255,0.06)' }} />
        ) : typeof value === 'number' ? (
          <p className="text-2xl font-extrabold" style={{ fontFamily: 'var(--font-heading)', color }}>
            <span ref={numRef}>0</span>
          </p>
        ) : (
          <p className="text-lg font-bold truncate" style={{ color }}>{value ?? '—'}</p>
        )}
        {sub && <p className="text-[10px] text-[var(--text-muted)] mt-0.5">{sub}</p>}
      </div>
    </div>
  )
}

// ─── Quick status dot ───────────────────────────────────────────────────────
function StatusDot({ online }) {
  if (online === null) return <div className="w-2 h-2 rounded-full bg-gray-500" />
  return (
    <div className="relative">
      <div className={`w-2 h-2 rounded-full ${online ? 'bg-emerald-400' : 'bg-red-400'}`} />
      {online && <div className="absolute inset-0 rounded-full bg-emerald-400 animate-ping opacity-40" />}
    </div>
  )
}

export default function DashboardOverview({ onToast }) {
  const navigate = useNavigate()
  const [jobs, setJobs]         = useState([])
  const [loading, setLoading]   = useState(true)
  const [url, setUrl]           = useState('')
  const [urlErr, setUrlErr]     = useState('')
  const [health, setHealth]     = useState(null)
  const { activeJob, isRunning } = useActiveJob()
  const headerRef = useRef(null)
  const tableRef  = useRef(null)

  // Load history
  useEffect(() => {
    getHistory()
      .then(data => {
        const list = Array.isArray(data) ? data : (data?.jobs ?? data?.items ?? [])
        setJobs(list)
      })
      .catch(() => setJobs([]))
      .finally(() => setLoading(false))
  }, [])

  // Backend health (silent, no toast)
  useEffect(() => {
    checkHealth().then(setHealth).catch(() => setHealth(null))
  }, [])

  // GSAP entrance
  useEffect(() => {
    if (!headerRef.current) return
    gsap.fromTo(
      headerRef.current.querySelectorAll('[data-g]'),
      { opacity: 0, y: 20 },
      { opacity: 1, y: 0, duration: 0.5, stagger: 0.08, ease: 'power2.out', delay: 0.05 }
    )
  }, [])

  useEffect(() => {
    if (!tableRef.current || loading) return
    const rows = tableRef.current.querySelectorAll('[data-row]')
    gsap.fromTo(rows, { opacity: 0, x: -8 }, { opacity: 1, x: 0, stagger: 0.04, duration: 0.3, ease: 'power2.out' })
  }, [loading, jobs])

  // Derived stats
  const totalTests   = jobs.length
  const totalBugs    = jobs.reduce((s, j) => s + (j.bugs_count ?? 0), 0)
  const lastTest     = jobs[0]?.created_at ? formatDate(jobs[0].created_at) : '—'
  const domainCounts = {}
  jobs.forEach(j => {
    if (!j.url) return
    try { const h = new URL(j.url).hostname; domainCounts[h] = (domainCounts[h] ?? 0) + 1 } catch {}
  })
  const topDomain = Object.entries(domainCounts).sort((a, b) => b[1] - a[1])[0]?.[0] ?? null

  const recent = jobs.slice(0, 5)

  const isValidUrl = s => { try { const u = new URL(s); return u.protocol === 'http:' || u.protocol === 'https:' } catch { return false } }

  const handleQuickTest = e => {
    e.preventDefault()
    const t = url.trim()
    if (!t) { setUrlErr('Enter a URL'); return }
    if (!isValidUrl(t)) { setUrlErr('Must start with https://'); return }
    navigate('/test', { state: { prefillUrl: t } })
  }

  const isOnline = health?.status === 'ok' || health?.status === 'online' || health?.status === 'healthy'

  return (
    <div
      className="min-h-screen"
      style={{ background: 'radial-gradient(ellipse 70% 40% at 50% 0%, rgba(99,102,241,0.06) 0%, transparent 65%)' }}
    >
      <div className="max-w-4xl mx-auto px-5 sm:px-6 py-10" ref={headerRef}>

        {/* ── Header ── */}
        <div data-g className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl animated-gradient flex items-center justify-center shadow-lg">
              <LayoutDashboard size={18} className="text-white" />
            </div>
            <div>
              <h1
                className="text-xl font-bold text-[var(--text-primary)]"
                style={{ fontFamily: 'var(--font-heading)' }}
              >
                Dashboard
              </h1>
              <p className="text-xs text-[var(--text-muted)]">WebSpector overview</p>
            </div>
          </div>
          <button
            className="btn-primary flex items-center gap-2 text-sm px-5 py-2.5"
            onClick={() => navigate('/test')}
          >
            <Plus size={15} /> New Test
          </button>
        </div>

        {/* ── Active test banner ── */}
        {activeJob && (
          <div
            data-g
            className="mb-6 flex items-center gap-3 rounded-2xl px-4 py-3.5 cursor-pointer transition-all hover:opacity-90"
            style={{
              background: isRunning
                ? 'linear-gradient(135deg, rgba(99,102,241,0.1), rgba(139,92,246,0.05))'
                : 'linear-gradient(135deg, rgba(16,185,129,0.1), rgba(16,185,129,0.03))',
              border: `1px solid ${isRunning ? 'rgba(99,102,241,0.28)' : 'rgba(16,185,129,0.28)'}`,
            }}
            onClick={() => navigate('/test')}
          >
            <div className={`w-2 h-2 rounded-full flex-shrink-0 ${isRunning ? 'bg-indigo-400 animate-pulse' : 'bg-emerald-400'}`} />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold" style={{ color: isRunning ? '#818CF8' : '#6EE7B7' }}>
                {isRunning ? '⚡ Test in progress…' : '✓ Test completed!'}
              </p>
              <p className="text-xs text-[var(--text-muted)] font-mono truncate mt-0.5">{activeJob.url}</p>
            </div>
            <ArrowRight size={14} className="text-[var(--text-muted)] flex-shrink-0" />
          </div>
        )}

        {/* ── Stats Row ── */}
        <div data-g className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-8">
          <StatCard
            label="Total Tests"
            value={totalTests}
            icon={Activity}
            color="#6366F1"
            loading={loading}
          />
          <StatCard
            label="Bugs Found"
            value={totalBugs}
            icon={Bug}
            color="#EF4444"
            loading={loading}
          />
          <StatCard
            label="Last Test"
            value={jobs[0]?.created_at ? formatDate(jobs[0].created_at).split(',')[0] : '—'}
            icon={Clock}
            color="#F59E0B"
            loading={loading}
          />
          <StatCard
            label="Top Domain"
            value={topDomain ? topDomain.replace('www.', '') : '—'}
            icon={Globe}
            color="#10B981"
            loading={loading}
          />
        </div>

        {/* ── Recent Tests ── */}
        <div data-g className="mb-8">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold uppercase tracking-widest text-[var(--text-muted)]">Recent Tests</h2>
            {jobs.length > 5 && (
              <button
                className="text-xs text-indigo-400 hover:text-indigo-300 transition-colors flex items-center gap-1"
                onClick={() => navigate('/history')}
              >
                View all <ChevronRight size={11} />
              </button>
            )}
          </div>

          {loading ? (
            <div className="flex justify-center py-8">
              <Spinner size={24} className="text-indigo-400" />
            </div>
          ) : recent.length === 0 ? (
            /* ── Empty state ── */
            <div
              className="glass rounded-2xl p-12 flex flex-col items-center text-center"
              style={{
                background: 'linear-gradient(135deg, rgba(99,102,241,0.05), rgba(139,92,246,0.02))',
                borderColor: 'rgba(99,102,241,0.15)',
              }}
            >
              <div className="w-16 h-16 rounded-2xl animated-gradient flex items-center justify-center mb-4 shadow-lg">
                <Zap size={26} className="text-white" />
              </div>
              <h3 className="text-lg font-bold text-[var(--text-primary)] mb-2" style={{ fontFamily: 'var(--font-heading)' }}>
                No tests yet
              </h3>
              <p className="text-sm text-[var(--text-muted)] mb-6 max-w-xs">
                Run your first automated QA test. WebSpector finds real bugs in minutes.
              </p>
              <button
                className="btn-primary flex items-center gap-2 text-sm px-6 py-2.5"
                onClick={() => navigate('/test')}
              >
                <Zap size={15} /> Run Your First Test
              </button>
            </div>
          ) : (
            <GlassCard className="overflow-hidden" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
              {/* Table header */}
              <div
                className="grid grid-cols-[1fr_auto_auto_auto] gap-3 px-5 py-3 border-b border-[var(--border-color)]"
                style={{ background: 'rgba(255,255,255,0.02)' }}
              >
                <span className="text-[10px] font-bold uppercase tracking-widest text-[var(--text-muted)]">URL</span>
                <span className="text-[10px] font-bold uppercase tracking-widest text-[var(--text-muted)] hidden sm:block">Date</span>
                <span className="text-[10px] font-bold uppercase tracking-widest text-[var(--text-muted)]">Status</span>
                <span className="text-[10px] font-bold uppercase tracking-widest text-[var(--text-muted)] text-center">Bugs</span>
              </div>
              <div ref={tableRef}>
                {recent.map((job, i) => {
                  const id = job.id ?? job.job_id
                  const canView = job.status === 'COMPLETED'
                  return (
                    <div
                      key={id ?? i}
                      data-row
                      className={`grid grid-cols-[1fr_auto_auto_auto] gap-3 items-center px-5 py-4 border-b border-[rgba(255,255,255,0.04)] last:border-0 transition-colors ${canView ? 'cursor-pointer hover:bg-white/[0.025]' : ''}`}
                      onClick={() => canView && navigate(`/report/${id}`)}
                    >
                      {/* URL */}
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <Globe size={11} className="text-[var(--text-muted)] flex-shrink-0" />
                          <span className="font-mono text-xs text-[var(--text-secondary)] truncate">
                            {job.url
                              ? truncateUrl(job.url, 40)
                              : <span className="italic text-[var(--text-muted)]">Unknown URL</span>
                            }
                          </span>
                        </div>
                        <span className="text-[10px] text-[var(--text-muted)] font-mono mt-0.5 block ml-[18px]">#{id}</span>
                      </div>
                      {/* Date */}
                      <div className="hidden sm:flex items-center gap-1 text-[11px] text-[var(--text-muted)] whitespace-nowrap">
                        <Clock size={10} />
                        {formatDate(job.created_at).split(',')[0]}
                      </div>
                      {/* Status */}
                      <StatusBadge status={job.status} />
                      {/* Bug count */}
                      <div className="flex items-center justify-center gap-1">
                        {job.bugs_count > 0 ? (
                          <span className="flex items-center gap-1 text-xs font-bold text-red-400">
                            <Bug size={10} />{job.bugs_count}
                          </span>
                        ) : job.bugs_count === 0 ? (
                          <span className="text-xs font-bold text-emerald-400">0</span>
                        ) : (
                          <span className="text-xs text-[var(--text-muted)]">—</span>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            </GlassCard>
          )}
        </div>

        {/* ── Quick Start + System Status (side by side on md+) ── */}
        <div data-g className="grid md:grid-cols-2 gap-5 mb-8">

          {/* Quick Start */}
          <div>
            <h2 className="text-sm font-bold uppercase tracking-widest text-[var(--text-muted)] mb-3">Quick Start</h2>
            <GlassCard className="p-5 h-full" style={{ borderColor: 'rgba(99,102,241,0.12)' }}>
              <p className="text-xs text-[var(--text-muted)] mb-3">Run a quick test on any URL</p>
              <form onSubmit={handleQuickTest} noValidate className="flex flex-col gap-3">
                <div className="relative">
                  <Globe size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)]" />
                  <input
                    type="url"
                    className="input-glass pl-9 pr-4 py-2.5 text-sm w-full"
                    placeholder="https://example.com"
                    value={url}
                    onChange={e => { setUrl(e.target.value); setUrlErr('') }}
                    aria-label="Quick test URL"
                  />
                </div>
                {urlErr && <p className="text-xs text-red-400">{urlErr}</p>}
                <button type="submit" className="btn-primary flex items-center justify-center gap-2 text-sm px-5 py-2.5">
                  <Zap size={14} /> Run Test
                </button>
              </form>
              <p className="text-[11px] text-[var(--text-muted)] mt-3">
                Or{' '}
                <button className="text-indigo-400 hover:underline" onClick={() => navigate('/test')}>
                  go to New Test
                </button>{' '}
                for full options
              </p>
            </GlassCard>
          </div>

          {/* System Status */}
          <div>
            <h2 className="text-sm font-bold uppercase tracking-widest text-[var(--text-muted)] mb-3">System Status</h2>
            <GlassCard className="p-5 space-y-3 h-full" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
              {/* API status */}
              <div className="flex items-center gap-3 p-3 rounded-xl" style={{ background: 'rgba(255,255,255,0.02)' }}>
                <StatusDot online={health === null ? null : isOnline} />
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-semibold text-[var(--text-secondary)]">Backend API</p>
                  <p className="text-[11px] text-[var(--text-muted)] truncate">
                    {health === null ? 'Checking…' : isOnline ? `Online · ${health.ai_provider ?? ''}` : 'Offline'}
                  </p>
                </div>
                <span
                  className="text-[10px] font-bold px-2 py-0.5 rounded-full"
                  style={{
                    background: health === null ? 'rgba(255,255,255,0.05)' : isOnline ? 'rgba(16,185,129,0.15)' : 'rgba(239,68,68,0.15)',
                    color: health === null ? 'var(--text-muted)' : isOnline ? '#6EE7B7' : '#FCA5A5',
                    border: `1px solid ${health === null ? 'transparent' : isOnline ? 'rgba(16,185,129,0.3)' : 'rgba(239,68,68,0.3)'}`,
                  }}
                >
                  {health === null ? '…' : isOnline ? 'Healthy' : 'Down'}
                </span>
              </div>
              {/* AI Model */}
              <div className="flex items-center gap-3 p-3 rounded-xl" style={{ background: 'rgba(255,255,255,0.02)' }}>
                <Cpu size={14} className="text-indigo-400 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-semibold text-[var(--text-secondary)]">AI Model</p>
                  <p className="text-[11px] text-[var(--text-muted)] truncate">{health?.vision_model ?? health?.ai_provider ?? '—'}</p>
                </div>
              </div>
              {/* Version */}
              <div className="flex items-center gap-3 p-3 rounded-xl" style={{ background: 'rgba(255,255,255,0.02)' }}>
                <Shield size={14} className="text-purple-400 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-semibold text-[var(--text-secondary)]">Version</p>
                  <p className="text-[11px] text-[var(--text-muted)]">{health?.version ?? '1.0.0'}</p>
                </div>
              </div>
            </GlassCard>
          </div>
        </div>

        {/* ── Bottom CTA strip (only shown when no tests yet) ── */}
        {!loading && jobs.length === 0 && (
          <div
            data-g
            className="glass rounded-2xl p-5 flex items-center gap-4"
            style={{
              background: 'linear-gradient(135deg, rgba(99,102,241,0.07), rgba(139,92,246,0.03))',
              borderColor: 'rgba(99,102,241,0.2)',
            }}
          >
            <div className="w-10 h-10 rounded-xl bg-indigo-500/20 flex items-center justify-center flex-shrink-0">
              <Sparkles size={18} className="text-indigo-400" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-[var(--text-primary)]">Ready to find bugs?</p>
              <p className="text-xs text-[var(--text-muted)] mt-0.5">Enter any public URL and get a full QA report in minutes.</p>
            </div>
            <button
              className="btn-primary flex items-center gap-1.5 text-sm px-5 py-2.5 flex-shrink-0"
              onClick={() => navigate('/test')}
            >
              Start <ArrowRight size={14} />
            </button>
          </div>
        )}

      </div>
    </div>
  )
}
