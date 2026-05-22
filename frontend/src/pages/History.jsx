import React, { useEffect, useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { gsap } from 'gsap'
import {
  History as HistoryIcon, Search, ExternalLink, ArrowRight,
  Plus, Bug, Clock, Globe, RefreshCw, AlertCircle
} from 'lucide-react'
import { getHistory, getLocalHistory } from '../hooks/useApi'
import {
  GlassCard, StatusBadge, EmptyState, Spinner
} from '../components/ui/GlassCard'
import { formatDate, truncateUrl } from '../utils/formatters'

export default function History({ onToast }) {
  const navigate  = useNavigate()
  const [jobs, setJobs]       = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch]   = useState('')
  const tableRef = useRef(null)

  const loadJobs = () => {
    setLoading(true)
    getHistory()
      .then(data => {
        const list = Array.isArray(data) ? data : (data?.jobs ?? data?.items ?? [])
        setJobs(list)
      })
      .catch(() => setJobs(getLocalHistory()))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadJobs()
  }, [])

  // Animate rows entrance
  useEffect(() => {
    if (!tableRef.current || loading) return
    const rows = tableRef.current.querySelectorAll('[data-row]')
    gsap.fromTo(rows,
      { opacity: 0, y: 12 },
      { opacity: 1, y: 0, stagger: 0.04, duration: 0.35, ease: 'power2.out' }
    )
  }, [loading, jobs])

  const filtered = jobs.filter(j =>
    !search || (j.url ?? '').toLowerCase().includes(search.toLowerCase())
  )

  if (loading) return (
    <div className="flex items-center justify-center py-36">
      <Spinner size={32} className="text-indigo-400" />
    </div>
  )

  return (
    <div className="max-w-5xl mx-auto px-5 sm:px-6 py-10">

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-5 mb-8">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <div className="w-9 h-9 rounded-xl animated-gradient flex items-center justify-center">
              <HistoryIcon size={17} className="text-white" />
            </div>
            <h1
              className="text-xl font-bold text-[var(--text-primary)]"
              style={{ fontFamily: 'var(--font-heading)' }}
            >
              Test History
            </h1>
          </div>
          <p className="text-sm text-[var(--text-muted)] ml-12">
            {jobs.length} test{jobs.length !== 1 ? 's' : ''} · Click any completed job to view report
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* Search */}
          <div className="relative">
            <Search size={13} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)]" />
            <input
              className="input-glass pl-9 pr-4 py-2.5 text-sm w-56"
              placeholder="Filter by URL…"
              value={search}
              onChange={e => setSearch(e.target.value)}
              aria-label="Search history by URL"
            />
          </div>

          {/* Refresh button */}
          <button
            className="btn-ghost flex items-center gap-2 text-sm px-4 py-2.5"
            onClick={loadJobs}
          >
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> <span className="hidden sm:inline">Refresh</span>
          </button>

          {/* New test button */}
          <button
            className="btn-primary flex items-center gap-2 text-sm px-5 py-2.5"
            onClick={() => navigate('/test')}
          >
            <Plus size={15} /> New Test
          </button>
        </div>
      </div>

      {/* Empty state */}
      {filtered.length === 0 ? (
        <EmptyState
          icon={search ? Search : HistoryIcon}
          title={search ? 'No results' : 'No tests yet — run your first test'}
          description={
            search
              ? 'Try a different search term.'
              : ''
          }
          action={
            !search && (
              <button
                className="btn-primary px-6 py-2.5 text-sm flex items-center gap-2"
                onClick={() => navigate('/test')}
              >
                <Plus size={15} /> Start a Test
              </button>
            )
          }
        />
      ) : (
        <GlassCard className="overflow-hidden">
          {/* Table header */}
          <div className="grid grid-cols-[1fr_auto_auto_auto_auto] gap-4 px-5 py-3 border-b border-[var(--border-color)]"
               style={{ background: 'rgba(255,255,255,0.02)' }}>
            <span className="text-[11px] font-bold uppercase tracking-widest text-[var(--text-muted)]">URL</span>
            <span className="text-[11px] font-bold uppercase tracking-widest text-[var(--text-muted)] hidden md:block">Date</span>
            <span className="text-[11px] font-bold uppercase tracking-widest text-[var(--text-muted)]">Status</span>
            <span className="text-[11px] font-bold uppercase tracking-widest text-[var(--text-muted)] hidden sm:block text-center">Bugs</span>
            <span className="text-[11px] font-bold uppercase tracking-widest text-[var(--text-muted)] hidden md:block text-center">Pages</span>
          </div>

          {/* Rows */}
          <div ref={tableRef}>
            {filtered.map((job, i) => {
              const id = job.id ?? job.job_id
              const canView = job.status === 'COMPLETED'

              return (
                <div
                  key={id ?? i}
                  data-row
                  className={`grid grid-cols-[1fr_auto_auto_auto_auto] gap-4 px-5 py-4 border-b border-[rgba(255,255,255,0.04)] last:border-0 items-center transition-colors ${canView ? 'cursor-pointer hover:bg-white/[0.025]' : ''}`}
                  onClick={() => {
                    if (canView) navigate(`/report/${id}`)
                    else onToast?.('info', `Job is ${job.status?.toLowerCase()}. Check back later.`)
                  }}
                >
                  {/* URL */}
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <Globe size={12} className="text-[var(--text-muted)] flex-shrink-0" />
                      <span className="font-mono text-xs text-[var(--text-secondary)] truncate max-w-[160px] sm:max-w-xs">
                        {job.url ? truncateUrl(job.url, 40) : <span className="italic text-[var(--text-muted)]">Unknown URL</span>}
                      </span>
                      <a
                        href={job.url}
                        target="_blank"
                        rel="noreferrer"
                        onClick={e => e.stopPropagation()}
                        className="text-[var(--text-muted)] hover:text-indigo-400 transition-colors flex-shrink-0"
                        aria-label="Open URL in new tab"
                      >
                        <ExternalLink size={11} />
                      </a>
                    </div>
                    <span className="text-[10px] text-[var(--text-muted)] font-mono mt-0.5 block">
                      #{id}
                    </span>
                  </div>

                  {/* Date */}
                  <div className="hidden md:flex items-center gap-1.5 text-xs text-[var(--text-muted)]">
                    <Clock size={11} />
                    <span>{formatDate(job.created_at)}</span>
                  </div>

                  {/* Status */}
                  <div>
                    {(() => {
                      if (job.status === 'RUNNING' || job.status === 'PENDING') {
                        return (
                          <span className="badge-running px-2 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wide flex items-center gap-1.5 w-fit" style={{ background: 'rgba(99,102,241,0.1)', color: '#818CF8', border: '1px solid rgba(99,102,241,0.2)' }}>
                            <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse flex-shrink-0" />
                            {job.status}
                          </span>
                        )
                      }
                      if (job.status === 'FAILED') {
                        const err = job.error_message ? job.error_message.substring(0, 50) + (job.error_message.length > 50 ? '...' : '') : 'Test failed'
                        return (
                          <span title={err} className="badge-critical px-2 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wide flex items-center gap-1.5 w-fit">
                            <AlertCircle size={10} className="flex-shrink-0" />
                            Failed
                          </span>
                        )
                      }
                      if (job.status === 'COMPLETED') {
                        return <StatusBadge status={job.status} />
                      }
                      return <StatusBadge status={job.status} />
                    })()}
                  </div>

                  {/* Bug count */}
                  <div className="hidden sm:flex items-center justify-center gap-1">
                    {job.bugs_count > 0 ? (
                      <span className="flex items-center gap-1 text-sm font-bold text-red-400">
                        <Bug size={11} />
                        {job.bugs_count}
                      </span>
                    ) : job.bugs_count === 0 ? (
                      <span className="text-sm font-bold text-emerald-400">0</span>
                    ) : (
                      <span className="text-xs text-[var(--text-muted)]">—</span>
                    )}
                  </div>

                  {/* Pages */}
                  <div className="hidden md:block text-center text-xs text-[var(--text-muted)]">
                    {job.pages_tested ?? 1}
                  </div>
                </div>
              )
            })}
          </div>
        </GlassCard>
      )}
    </div>
  )
}
