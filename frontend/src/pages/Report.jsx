import React, { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { gsap } from 'gsap'
import {
  Download, ArrowLeft, Clock, Globe, Bug, CheckCircle,
  AlertTriangle, AlertCircle, BarChart2, Layers, Shield
} from 'lucide-react'
import { getJobReport } from '../hooks/useApi'
import {
  GlassCard, SeverityBadge, FilterPills, EmptyState,
  Spinner, SectionHeading
} from '../components/ui/GlassCard'
import BugCard from '../components/ui/BugCard'
import { formatDate, formatDateTime, formatDuration, getHostname, getFaviconUrl } from '../utils/formatters'
import { downloadReport } from '../utils/generateReport'
import { groupBugsByCategory } from '../utils/reportHelpers'

// ── Summary card with GSAP count-up ────────────────────────────────────
function SummaryCard({ label, value, icon: Icon, color = 'indigo' }) {
  const ref = useRef(null)

  useEffect(() => {
    const el = ref.current
    if (!el || typeof value !== 'number') return
    const obj = { v: 0 }
    gsap.to(obj, {
      v: value,
      duration: 1.5,
      ease: 'power2.out',
      onUpdate: () => { if (el) el.textContent = Math.round(obj.v) },
    })
  }, [value])

  const colorMap = {
    indigo:  { text: '#818CF8', bg: 'rgba(99,102,241,0.12)',  border: 'rgba(99,102,241,0.25)' },
    red:     { text: '#FCA5A5', bg: 'rgba(239,68,68,0.12)',   border: 'rgba(239,68,68,0.25)'  },
    amber:   { text: '#FCD34D', bg: 'rgba(245,158,11,0.12)',  border: 'rgba(245,158,11,0.25)' },
    emerald: { text: '#6EE7B7', bg: 'rgba(16,185,129,0.12)', border: 'rgba(16,185,129,0.25)' },
  }
  const c = colorMap[color]

  return (
    <GlassCard className="p-5" style={{ borderColor: c.border, background: c.bg }}>
      <div className="flex items-center justify-between mb-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
          {label}
        </p>
        {Icon && (
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{ background: c.bg, border: `1px solid ${c.border}` }}
          >
            <Icon size={15} style={{ color: c.text }} />
          </div>
        )}
      </div>
      <p
        ref={ref}
        className="text-3xl font-extrabold"
        style={{ fontFamily: 'var(--font-heading)', color: c.text }}
      >
        {typeof value === 'number' ? value : value ?? '—'}
      </p>
    </GlassCard>
  )
}

// ── FIX 3: Category Chart ────────────────────────────────────────────────
function CategoryChart({ grouped }) {
  if (!grouped || grouped.length === 0) return null

  // Total bugs across all categories
  const total = grouped.reduce((sum, g) => sum + g.bugs.length, 0)
  
  // Palette of colors for dynamic assignment
  const colors = [
    '#EF4444', '#F59E0B', '#10B981', '#3B82F6', '#8B5CF6', '#EC4899', '#06B6D4'
  ]

  return (
    <div style={{
      background: 'rgba(255,255,255,0.03)',
      border: '1px solid rgba(255,255,255,0.08)',
      borderRadius: 12,
      padding: '20px 24px',
      marginBottom: 16,
    }}>
      <div style={{
        fontSize: 11,
        fontWeight: 700,
        textTransform: 'uppercase',
        letterSpacing: '0.06em',
        color: '#94A3B8',
        marginBottom: 16,
      }}>
        Issues by Category
      </div>
      {grouped.map((group, index) => {
        const count = group.bugs.length;
        const color = colors[index % colors.length];
        const parts = group.label.split(' ');
        const icon = parts[0];
        const labelText = parts.slice(1).join(' ');
        
        return (
          <div key={group.id} style={{ marginBottom: 12 }}>
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              marginBottom: 6,
              fontSize: 13,
            }}>
              <span style={{ color: color, fontWeight: 600, display: 'flex', gap: '8px' }}>
                <span>{icon}</span>
                <span>{labelText}</span>
              </span>
              <span style={{ color: '#94A3B8' }}>
                {count} ({Math.round(count / total * 100)}%)
              </span>
            </div>
            <div style={{
              height: 7,
              background: 'rgba(255,255,255,0.05)',
              borderRadius: 4,
              overflow: 'hidden',
            }}>
              <div style={{
                height: '100%',
                width: `${(count / total) * 100}%`,
                background: color,
                borderRadius: 4,
                transition: 'width 0.8s ease',
              }} />
            </div>
          </div>
        )
      })}
    </div>
  )
}



// ── Demo data for Open House ──────────────────────────────────────────────
function getDemoReport(jobId) {
  const demos = {
    'demo-001': {
      job_id: 'demo-001',
      url: 'https://books.toscrape.com',
      status: 'COMPLETED',
      pages_tested: 5,
      total_bugs: 11,
      ai_provider: 'gemini',
      created_at: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
      duration_seconds: 247,
      pages: [
        {
          url: 'https://books.toscrape.com',
          title: 'Home',
          bugs: [
            { id: 'B001', severity: 'critical', title: 'Form submits without email validation', description: 'Newsletter signup form accepts empty email input and shows no validation error.', steps: ['Go to homepage', 'Click newsletter form', 'Leave email blank', 'Press Subscribe'], fix: 'Add HTML5 required attribute and JS validation before submit.', evidence: 'Form POST executed with empty payload.' },
            { id: 'B002', severity: 'major', title: 'Hero image missing alt text (WCAG 1.1.1)', description: 'The main hero banner image has an empty alt attribute, failing WCAG accessibility requirements.', steps: ['Inspect hero img element', 'Check alt attribute value'], fix: 'Add descriptive alt text: alt="Browse our extensive book catalogue"', evidence: '<img src="/hero.jpg" alt="">' },
            { id: 'B003', severity: 'minor', title: 'Price text has insufficient colour contrast', description: 'Sale price text (#a0a0a0 on #fff) has 2.3:1 contrast ratio, below WCAG AA 4.5:1 minimum.', steps: ['Open browser contrast checker', 'Inspect .price-color class'], fix: 'Change sale price colour to #666666 or darker for adequate contrast.', evidence: 'Contrast ratio: 2.3:1 (required: 4.5:1)' },
          ],
        },
        {
          url: 'https://books.toscrape.com/catalogue/page-2.html',
          title: 'Catalogue Page 2',
          bugs: [
            { id: 'B004', severity: 'critical', title: 'Pagination "Next" button crashes on last page', description: 'Clicking "next" on the final catalogue page causes a 404 redirect instead of disabling the button.', steps: ['Navigate to last catalogue page', 'Click "Next" button'], fix: 'Detect last page and disable/hide the Next button conditionally.', evidence: 'HTTP 404 at /catalogue/page-51.html' },
            { id: 'B005', severity: 'major', title: 'Add to basket button has no visual feedback', description: 'No loading state or confirmation is shown after clicking "Add to basket" — user cannot tell if action succeeded.', steps: ['Click any book cover', 'Click Add to Basket'], fix: 'Show a spinner during the async action and a toast notification on success.', evidence: 'Button state unchanged after click; no DOM update observed.' },
          ],
        },
      ],
    },
  }

  const report = demos[jobId]
  if (!report) {
    return {
      job_id: jobId,
      url: 'https://example.com',
      status: 'COMPLETED',
      pages_tested: 1,
      total_bugs: 2,
      ai_provider: 'gemini',
      created_at: new Date().toISOString(),
      duration_seconds: 90,
      pages: [{
        url: 'https://example.com',
        title: 'Home',
        bugs: [
          { id: 'B001', severity: 'major', title: 'Missing meta description', description: 'Page has no meta description tag, which impacts SEO and social sharing previews.', steps: ['View page source', 'Search for meta description'], fix: 'Add <meta name="description" content="..."> to <head>.', evidence: 'No <meta name="description"> found in page <head>.' },
          { id: 'B002', severity: 'minor', title: 'Favicon not specified', description: 'Browser shows default blank favicon icon in tab.', steps: ['Open site in browser', 'Observe browser tab icon'], fix: 'Add <link rel="icon" href="/favicon.ico"> to <head>.', evidence: 'No <link rel="icon"> in page <head>.' },
        ],
      }],
    }
  }

  report.bugs = report.pages.flatMap(p => p.bugs)
  return report
}

export default function Report({ onToast }) {

  const { jobId } = useParams()
  const navigate  = useNavigate()
  const [report, setReport]         = useState(null)
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState(null)
  const [filter, setFilter]         = useState('all')
  const [pageFilter, setPageFilter] = useState('all')
  const headerRef = useRef(null)
  const listRef   = useRef(null)

  useEffect(() => {
    if (!jobId) return
    setLoading(true)

    if (jobId.startsWith('demo-')) {
      setTimeout(() => {
        setReport(getDemoReport(jobId))
        setLoading(false)
      }, 600)
      return
    }

    getJobReport(jobId)
      .then(data => { setReport(data); setLoading(false) })
      .catch(err => {
        const msg = err.response?.data?.detail ?? err.message ?? 'Failed to load report'
        setError(msg)
        setLoading(false)
        onToast?.('error', msg)
      })
  }, [jobId, onToast])

  // GSAP entrance
  useEffect(() => {
    if (!report || !headerRef.current) return
    gsap.fromTo(
      headerRef.current.querySelectorAll('[data-gsap]'),
      { opacity: 0, y: 20 },
      { opacity: 1, y: 0, duration: 0.5, stagger: 0.08, ease: 'power2.out' }
    )
  }, [report])

  // List re-animation on filter change
  useEffect(() => {
    if (!listRef.current) return
    const children = listRef.current.children
    if (children.length === 0) return
    gsap.fromTo(children,
      { opacity: 0, y: 10 },
      { opacity: 1, y: 0, duration: 0.25, stagger: 0.04, ease: 'power2.out' }
    )
  }, [filter, pageFilter])

  if (loading) return (
    <div className="flex flex-col items-center justify-center py-36 gap-4">
      <div className="relative">
        <div className="w-16 h-16 rounded-2xl animated-gradient flex items-center justify-center">
          <Bug size={26} className="text-white" />
        </div>
        <div className="absolute -inset-1 rounded-2xl bg-indigo-500/20 animate-pulse -z-10" />
      </div>
      <p className="text-[var(--text-muted)] text-sm">Loading report…</p>
    </div>
  )

  if (error) return (
    <div className="max-w-2xl mx-auto px-6 py-12">
      <EmptyState
        icon={AlertCircle}
        title="Failed to load report"
        description={error}
        action={
          <button className="btn-ghost" onClick={() => navigate(-1)}>
            <ArrowLeft size={14} className="inline mr-1" /> Go back
          </button>
        }
      />
    </div>
  )

  if (!report) return null

  const {
    summary, bugs_found, bugs,
    multi_page, pages_urls = [], pages = [],
    url_tested, url, created_at, completed_at,
    ai_provider, duration_seconds, pages_tested,
  } = report

  // Handle both API shape (bugs_found, url_tested) and demo shape (bugs, url)
  const rawBugs  = bugs_found ?? bugs ?? []
  const allBugs = rawBugs.map(b => ({ ...b }))

  // Group all bugs by category order first to compute sequential display numbers
  const allBugsGrouped = groupBugsByCategory(allBugs)
  let currentNum = 1
  allBugsGrouped.forEach(group => {
    group.bugs.forEach(b => {
      b.displayNumber = currentNum++
    })
  })

  const siteUrl  = url_tested ?? url ?? ''
  const duration = duration_seconds
    ? formatDuration(duration_seconds)
    : (created_at && completed_at
      ? formatDuration((new Date(completed_at) - new Date(created_at)) / 1000)
      : '—')

  const pagesList = pages.length > 0 ? pages : (multi_page?.pages_tested ?? [])

  const totalBugs    = allBugs.length
  const criticalBugs = allBugs.filter(b => b.severity === 'critical')
  const majorBugs    = allBugs.filter(b => b.severity === 'major')
  const minorBugs    = allBugs.filter(b => b.severity === 'minor')

  const severityFilters = [
    { value: 'all',      label: 'All Bugs', count: totalBugs           },
    { value: 'critical', label: 'Critical',  count: criticalBugs.length },
    { value: 'major',    label: 'Major',     count: majorBugs.length    },
    { value: 'minor',    label: 'Minor',     count: minorBugs.length    },
  ]

  // Apply severity + page filters
  let visible = allBugs
  if (filter !== 'all') visible = visible.filter(b => b.severity === filter)
  if (pageFilter !== 'all') visible = visible.filter(b => (b.found_on_page ?? b.page_url) === pageFilter)

  // FIX 2: Group visible bugs by category; hide empty groups
  const grouped = groupBugsByCategory(visible)

  // For charts we always use allBugs (unfiltered)
  const allGrouped = groupBugsByCategory(allBugs)

  const favicon = getFaviconUrl(siteUrl)

  return (
    <div className="max-w-4xl mx-auto px-5 sm:px-6 py-10">

      {/* Back */}
      <button
        className="btn-ghost flex items-center gap-2 text-sm mb-8 px-4 py-2"
        onClick={() => navigate(-1)}
      >
        <ArrowLeft size={14} /> Back
      </button>

      {/* ── Report Header ── */}
      <div ref={headerRef} className="mb-8">
        {/* Site row */}
        <div data-gsap className="flex items-center gap-3 mb-5">
          {favicon && (
            <img
              src={favicon}
              alt=""
              className="w-6 h-6 rounded"
              onError={e => { e.target.style.display = 'none' }}
            />
          )}
          <Globe size={16} className="text-[var(--text-muted)]" />
          <a
            href={siteUrl}
            target="_blank"
            rel="noreferrer"
            className="text-sm font-mono text-indigo-400 hover:text-indigo-300 truncate max-w-md transition-colors"
          >
            {siteUrl}
          </a>
        </div>

        <h1
          data-gsap
          className="text-2xl md:text-3xl font-extrabold text-[var(--text-primary)] mb-4"
          style={{ fontFamily: 'var(--font-heading)' }}
        >
          QA Report
        </h1>

        {/* Meta row */}
        <div data-gsap className="flex flex-wrap gap-5 text-xs text-[var(--text-muted)] mb-5">
          <span className="flex items-center gap-1.5">
            <Clock size={12} className="text-indigo-400" />
            {formatDateTime(completed_at ?? created_at)}
          </span>
          <span className="flex items-center gap-1.5">
            <BarChart2 size={12} className="text-purple-400" />
            Duration: {duration}
          </span>
          {(multi_page || pages_tested > 1 || pagesList.length > 1) && (
            <span className="flex items-center gap-1.5">
              <Layers size={12} className="text-amber-400" />
              {pages_tested ?? summary?.pages_tested ?? pagesList.length ?? pages_urls.length} pages tested
            </span>
          )}
          {ai_provider && (
            <span className="flex items-center gap-1.5">
              <Shield size={12} className="text-emerald-400" />
              {ai_provider === 'anthropic' ? 'Claude' : 'Gemini'} AI
            </span>
          )}
        </div>

        {/* Severity pills row */}
        <div data-gsap className="flex flex-wrap gap-2 mb-6">
          {criticalBugs.length > 0 && (
            <span className="badge-critical px-3 py-1.5 rounded-full text-xs font-bold flex items-center gap-1.5">
              <AlertCircle size={11} /> {criticalBugs.length} Critical
            </span>
          )}
          {majorBugs.length > 0 && (
            <span className="badge-major px-3 py-1.5 rounded-full text-xs font-bold flex items-center gap-1.5">
              <AlertTriangle size={11} /> {majorBugs.length} Major
            </span>
          )}
          {minorBugs.length > 0 && (
            <span className="badge-minor px-3 py-1.5 rounded-full text-xs font-bold flex items-center gap-1.5">
              <Bug size={11} /> {minorBugs.length} Minor
            </span>
          )}
          {totalBugs === 0 && (
            <span className="badge-success px-3 py-1.5 rounded-full text-xs font-bold flex items-center gap-1.5">
              <CheckCircle size={11} /> No bugs found
            </span>
          )}
          <button
            data-gsap
            className="btn-ghost flex items-center gap-2 text-xs px-4 py-1.5 ml-auto"
            onClick={() => downloadReport(report, siteUrl)}
          >
            <Download size={12} /> Download PDF
          </button>
        </div>

        {/* Summary cards */}
        <div data-gsap className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
          <SummaryCard
            label="Bugs Found"
            value={summary?.bugs_found ?? totalBugs}
            icon={Bug}
            color="indigo"
          />
          <SummaryCard
            label="Critical"
            value={summary?.critical_bugs ?? criticalBugs.length}
            icon={AlertCircle}
            color="red"
          />
          <SummaryCard
            label="Tests Run"
            value={summary?.total_tests_run ?? 0}
            icon={BarChart2}
            color="amber"
          />
          <SummaryCard
            label="Pages Tested"
            value={summary?.pages_tested ?? 1}
            icon={Layers}
            color="emerald"
          />
        </div>

        {totalBugs > 0 && (
          <div data-gsap className="grid grid-cols-1 gap-4 mb-2">
            <CategoryChart grouped={allGrouped} />
          </div>
        )}
      </div>

      {/* ── Multi-page tabs ── */}
      {multi_page && pages_urls.length > 0 && (
        <div className="mb-5 flex flex-wrap gap-2">
          <button
            className={`filter-pill ${pageFilter === 'all' ? 'active' : ''}`}
            onClick={() => setPageFilter('all')}
          >
            All pages ({totalBugs})
          </button>
          {pages_urls.map(p => {
            const cnt = allBugs.filter(b => b.found_on_page === p).length
            return (
              <button
                key={p}
                className={`filter-pill font-mono text-xs ${pageFilter === p ? 'active' : ''}`}
                onClick={() => setPageFilter(p)}
              >
                {getHostname(p)} ({cnt})
              </button>
            )
          })}
        </div>
      )}

      {/* ── Severity filter ── */}
      <div className="mb-6">
        <FilterPills options={severityFilters} value={filter} onChange={setFilter} />
      </div>

      {/* ── FIX 2: Grouped bug list ── */}
      {visible.length === 0 ? (
        <EmptyState
          icon={CheckCircle}
          title={filter === 'all' ? 'No bugs found!' : `No ${filter} bugs`}
          description={
            filter === 'all'
              ? 'WebSpector found no issues on this page. Great work!'
              : 'Try switching to a different severity filter.'
          }
        />
      ) : (
        <div ref={listRef}>
          {grouped.map(group => (
            <section key={group.id} style={{ marginBottom: 32 }}>
              {/* Category header */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                marginBottom: 14,
                paddingBottom: 10,
                borderBottom: '1px solid rgba(255,255,255,0.07)',
              }}>
                <h2 style={{
                  fontSize: 14,
                  fontWeight: 700,
                  color: '#F1F5F9',
                  margin: 0,
                }}>
                  {group.label}
                </h2>
                <span style={{
                  fontSize: 11,
                  background: 'rgba(99,102,241,0.15)',
                  color: '#818CF8',
                  border: '1px solid rgba(99,102,241,0.2)',
                  padding: '2px 8px',
                  borderRadius: 10,
                  fontWeight: 600,
                }}>
                  {group.bugs.length} issue{group.bugs.length !== 1 ? 's' : ''}
                </span>
              </div>

              {/* Bug cards in this category */}
              <div className="space-y-3">
                {group.bugs.map(bug => (
                  <BugCard key={bug.bug_id ?? bug.id ?? bug.title} bug={bug} />
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  )
}
