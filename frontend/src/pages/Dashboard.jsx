import React, { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { gsap } from 'gsap'
import {
  Globe, ChevronDown, ChevronUp, Zap, Cpu,
  Layers, FileText, AlertCircle, X, Sparkles,
  Clock, Shield
} from 'lucide-react'
import { GlassCard, Spinner } from '../components/ui/GlassCard'
import StageIndicator from '../components/ui/StageIndicator'
import { submitTest } from '../hooks/useApi'
import { useActiveJob } from '../context/ActiveJobContext'

const PAGE_SCOPE_OPTIONS = [
  {
    value: 'single',
    label: 'Single Page',
    icon: FileText,
    desc: 'One URL only',
    color: '#6366F1',
  },
  {
    value: 'limited',
    label: 'Up to N Pages',
    icon: Layers,
    desc: 'Crawl & test multiple',
    color: '#8B5CF6',
  },
  {
    value: 'full',
    label: 'Full Site',
    icon: Globe,
    desc: 'Maximum coverage',
    color: '#A78BFA',
  },
]

const AI_OPTIONS = [
  {
    value: 'gemini',
    label: 'Gemini',
    sub: 'Fast',
    icon: Zap,
    color: '#6366F1',
    desc: 'Google\'s Gemini model — optimised for speed',
  },
  {
    value: 'anthropic',
    label: 'Claude',
    sub: 'Accurate',
    icon: Sparkles,
    color: '#8B5CF6',
    desc: 'Anthropic\'s Claude — deeper analysis',
  },
]

const TIPS = [
  'Multi-page crawl discovers in-site links automatically',
  'Tests run across 3 viewports: desktop, tablet & mobile',
  'Every bug includes evidence and a suggested fix',
  'Average scan takes 2–6 minutes depending on page complexity',
]

// === Fix 2 & 5: Adaptive polling and cancel endpoint ===
function useTestJob(jobId, initialStatus, startedAt, navigate, onToast, clearJob, updateJob) {
  const [error, setError] = useState(null)
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    if (!jobId || initialStatus === 'COMPLETED' || initialStatus === 'FAILED') return
    const startTimeMs = startedAt ? new Date(startedAt).getTime() : Date.now()
    
    // Update elapsed state every second for the UI
    const timer = setInterval(() => setElapsed(Date.now() - startTimeMs), 1000)
    return () => clearInterval(timer)
  }, [jobId, initialStatus, startedAt])

  useEffect(() => {
    // Only poll if we have a job and it's not already finished
    if (!jobId || initialStatus === 'COMPLETED' || initialStatus === 'FAILED') return

    let isCancelled = false
    let pollTimeout = null
    const startTimeMs = startedAt ? new Date(startedAt).getTime() : Date.now()

    const poll = async () => {
      if (isCancelled) return

      const timeElapsed = Date.now() - startTimeMs

      // Auto-fail after 20 minutes
      if (timeElapsed > 1200000) {
        setError('quota')
        clearJob()
        return
      }

      try {
        const { api } = await import('../lib/api')
        const data = await api.get(`/api/test/${jobId}/status`)
        const status = data.status || data.Status || ''
        const realStage = data.current_stage || 0
        const errorMsg = data.error_message || ''
        
        console.log('[Poll] Status:', status, 'JobId:', jobId, 'Stage:', realStage)
        
        // Update stage from REAL backend data
        if (realStage > 0) {
          updateJob({ statusData: data })
        }
        
        if (status === 'COMPLETED' || status === 'completed') {
          updateJob({ status: 'COMPLETED', statusData: data })
          
          try {
            const { getJobReport, saveJobToHistory } = await import('../hooks/useApi')
            const report = await getJobReport(jobId)
            await saveJobToHistory({
              id: jobId,
              url: data.url,
              status: 'COMPLETED',
              created_at: report?.created_at || new Date().toISOString(),
              completed_at: new Date().toISOString(),
              bugs_count: report?.summary?.bugs_found || (report?.bugs_found?.length || 0),
              pages_tested: report?.summary?.pages_tested || 1,
            })
          } catch(e) { console.error('History save error', e) }

          onToast?.('success', 'Test completed! Report is ready.')
          setTimeout(() => {
            navigate(`/report/${jobId}`)
            clearJob()
          }, 1500)
          return
          
        } else if (status === 'FAILED' || status === 'failed') {
          const isQuotaError = (
            errorMsg.includes('quota') ||
            errorMsg.includes('429') ||
            errorMsg.includes('All models failed') ||
            errorMsg.includes('rate limit')
          )
          
          if (isQuotaError) {
            setError('quota')
            onToast?.('error', 'AI Quota limit reached')
          } else {
            setError(errorMsg || 'generic')
            onToast?.('error', 'Test failed: ' + (errorMsg || 'Unknown error'))
          }
          // Do NOT call clearJob() here!
          // We want the StageIndicator to display the failure state.
          // The user will clear it manually when they click "Try Again".
          updateJob({ status: 'FAILED' })
          return
        }
      } catch (err) {
        console.error('[Poll] Error:', err)
      }

      if (!isCancelled) {
        let pollDelay = 3000
        if (timeElapsed > 600000) pollDelay = 20000
        else if (timeElapsed > 300000) pollDelay = 10000
        pollTimeout = setTimeout(poll, pollDelay)
      }
    }
    
    poll()
    
    return () => {
      isCancelled = true
      clearTimeout(pollTimeout)
    }
  }, [jobId, initialStatus, startedAt, navigate, onToast, clearJob, updateJob])

  return { elapsed, error }
}

export default function Dashboard({ onToast }) {
  const navigate = useNavigate()
  const [url, setUrl]               = useState('')
  const [urlError, setUrlError]     = useState('')
  const [showOptions, setShowOptions] = useState(false)
  const [pageScope, setPageScope]   = useState('single')
  const [maxPages, setMaxPages]     = useState(5)
  const [aiProv, setAiProv]         = useState('gemini')
  const [submitting, setSubmitting] = useState(false)
  const [tipIdx, setTipIdx]         = useState(0)
  const formRef   = useRef(null)
  const statusRef = useRef(null)

  const { activeJob, isRunning, startJob, clearJob, updateJob, updateProgress } = useActiveJob()
  const jobId     = activeJob?.jobId
  const jobStatus = activeJob?.statusData ?? (activeJob ? { status: activeJob.status, url: activeJob.url } : null)
  const reset     = clearJob

  const { elapsed, error } = useTestJob(
    jobId, 
    activeJob?.status, 
    activeJob?.startedAt, 
    navigate, 
    onToast, 
    clearJob,
    updateJob
  )

  const handleCancelJob = async () => {
    try {
      if (jobId) {
        const { api } = await import('../lib/api')
        await api.post(`/api/test/${jobId}/cancel`, {})
        onToast?.('info', 'Test cancelled')
      }
    } catch (err) {
      console.error('Cancel failed:', err)
    } finally {
      clearJob()
    }
  }

  // Rotate tips
  useEffect(() => {
    const t = setInterval(() => setTipIdx(i => (i + 1) % TIPS.length), 5000)
    return () => clearInterval(t)
  }, [])

  // Animate form entrance
  useEffect(() => {
    if (formRef.current) {
      gsap.fromTo(formRef.current,
        { opacity: 0, y: 28 },
        { opacity: 1, y: 0, duration: 0.6, ease: 'power3.out', delay: 0.1 }
      )
    }
  }, [])

  // Animate status panel appearance
  useEffect(() => {
    if (statusRef.current && (jobStatus || isRunning)) {
      gsap.fromTo(statusRef.current,
        { opacity: 0, y: 20, scale: 0.98 },
        { opacity: 1, y: 0, scale: 1, duration: 0.4, ease: 'power2.out' }
      )
    }
  }, [!!jobStatus || isRunning])

  const isValidUrl = (s) => {
    try { const u = new URL(s); return u.protocol === 'http:' || u.protocol === 'https:' }
    catch { return false }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setUrlError('')
    const trimmed = url.trim()
    if (!trimmed) { setUrlError('Please enter a URL to test.'); return }
    if (!isValidUrl(trimmed)) { setUrlError('Enter a valid URL starting with https://'); return }

    setSubmitting(true)
    try {
      const data = await submitTest({
        url: trimmed,
        pageScope,
        maxPages: pageScope === 'limited' ? maxPages : undefined,
        aiProvider: aiProv,
      })
      startJob(data.job_id, trimmed, data)
    } catch (err) {
      const msg = err.response?.data?.detail ?? err.message ?? 'Submission failed'
      setUrlError(msg)
      onToast?.('error', msg)
    } finally {
      setSubmitting(false)
    }
  }

  const isBusy = submitting || isRunning

  return (
    <div
      className="min-h-screen"
      style={{
        background: 'radial-gradient(ellipse 60% 40% at 50% 0%, rgba(99,102,241,0.07) 0%, transparent 70%)',
      }}
    >
    <div className="max-w-2xl mx-auto px-5 sm:px-6 py-12">

      {/* Header */}
      <div className="mb-10 text-center">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold border border-indigo-500/30 bg-indigo-500/10 text-indigo-300 mb-5">
          <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse" />
          Agentic QA Engine Ready
        </div>
        <h1
          className="text-3xl md:text-4xl font-extrabold text-[var(--text-primary)] mb-3"
          style={{ fontFamily: 'var(--font-heading)' }}
        >
          Analyze Any Website
        </h1>
        <p className="text-[var(--text-secondary)] max-w-sm mx-auto">
          Enter a URL below. WebSpector autonomously runs 19+ tests and delivers a full bug report.
        </p>
      </div>

      <div ref={formRef}>
        {/* Main form card */}
        <GlassCard className="p-6 mb-4">
          <form onSubmit={handleSubmit} noValidate>

            {/* URL Input — large + prominent */}
            <div className="relative mb-4">
              <Globe
                size={18}
                className="absolute left-4 top-1/2 -translate-y-1/2 pointer-events-none"
                style={{ color: url ? '#6366F1' : 'var(--text-muted)' }}
              />
              <input
                id="url-input"
                type="url"
                className="input-glass py-4 pl-12 pr-4 text-base"
                placeholder="https://example.com"
                value={url}
                onChange={e => { setUrl(e.target.value); setUrlError('') }}
                disabled={isBusy}
                aria-label="Target website URL"
                aria-describedby={urlError ? 'url-error' : undefined}
                autoComplete="url"
                style={{ fontSize: '1rem' }}
              />
            </div>

            {/* URL Error */}
            {urlError && (
              <div
                id="url-error"
                role="alert"
                className="mb-4 flex items-center gap-2 text-sm px-3 py-2 rounded-xl"
                style={{ background: 'rgba(239,68,68,0.08)', color: '#FCA5A5', border: '1px solid rgba(239,68,68,0.2)' }}
              >
                <AlertCircle size={14} className="flex-shrink-0" />
                {urlError}
              </div>
            )}

            {/* Options toggle */}
            <button
              type="button"
              className="flex items-center gap-2 text-sm text-[var(--text-muted)] hover:text-[var(--text-secondary)] mb-3 transition-colors py-1"
              onClick={() => setShowOptions(o => !o)}
              aria-expanded={showOptions}
            >
              {showOptions ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
              <span>{showOptions ? 'Hide options' : 'Customize test options'}</span>
            </button>

            {/* Expandable options */}
            <div className={`accordion-content ${showOptions ? 'open' : ''} mb-5`}>
              <div className="pt-2 space-y-6">

                {/* AI Provider */}
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-3">
                    AI Model
                  </p>
                  <div className="grid grid-cols-2 gap-3">
                    {AI_OPTIONS.map(opt => {
                      const Icon = opt.icon
                      const active = aiProv === opt.value
                      return (
                        <button
                          key={opt.value}
                          type="button"
                          disabled={isBusy}
                          onClick={() => setAiProv(opt.value)}
                          className="relative p-4 rounded-xl border text-left transition-all"
                          style={{
                            borderColor: active ? `${opt.color}60` : 'var(--border-color)',
                            background: active ? `${opt.color}12` : 'transparent',
                            boxShadow: active ? `0 0 20px ${opt.color}15` : 'none',
                          }}
                        >
                          {active && (
                            <div
                              className="absolute top-2 right-2 w-2 h-2 rounded-full"
                              style={{ background: opt.color, boxShadow: `0 0 6px ${opt.color}` }}
                            />
                          )}
                          <Icon size={16} className="mb-2" style={{ color: active ? opt.color : 'var(--text-muted)' }} />
                          <p className="text-sm font-bold" style={{ color: active ? opt.color : 'var(--text-secondary)' }}>
                            {opt.label}
                            <span className="ml-1.5 text-xs font-normal opacity-70">— {opt.sub}</span>
                          </p>
                          <p className="text-xs text-[var(--text-muted)] mt-0.5 leading-snug">{opt.desc}</p>
                        </button>
                      )
                    })}
                  </div>
                </div>

                {/* Page scope */}
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-3">
                    Page Scope
                  </p>
                  <div className="grid grid-cols-3 gap-2">
                    {PAGE_SCOPE_OPTIONS.map(({ value, label, icon: Icon, desc, color }) => {
                      const active = pageScope === value
                      return (
                        <button
                          key={value}
                          type="button"
                          disabled={isBusy}
                          onClick={() => setPageScope(value)}
                          className="rounded-xl border p-3 text-left transition-all"
                          style={{
                            borderColor: active ? `${color}60` : 'var(--border-color)',
                            background: active ? `${color}10` : 'transparent',
                          }}
                        >
                          <Icon size={16} style={{ color: active ? color : 'var(--text-muted)' }} />
                          <p className="text-xs font-semibold mt-1.5" style={{ color: active ? color : 'var(--text-secondary)' }}>
                            {label}
                          </p>
                          <p className="text-[10px] text-[var(--text-muted)] mt-0.5">{desc}</p>
                        </button>
                      )
                    })}
                  </div>

                  {/* Pages slider */}
                  {pageScope === 'limited' && (
                    <div className="mt-4 px-1 py-4 rounded-xl" style={{ background: 'rgba(139,92,246,0.05)', border: '1px solid rgba(139,92,246,0.15)' }}>
                      <div className="flex justify-between text-xs mb-2 px-1">
                        <span className="text-[var(--text-muted)]">Max pages to crawl &amp; test</span>
                        <span className="font-bold text-purple-300">{maxPages} pages</span>
                      </div>
                      <input
                        type="range"
                        min={2} max={10} step={1}
                        value={maxPages}
                        onChange={e => setMaxPages(Number(e.target.value))}
                        className="w-full"
                        style={{ accentColor: '#8B5CF6' }}
                        aria-label="Maximum pages to test"
                      />
                      <div className="flex justify-between text-[10px] text-[var(--text-muted)] mt-1 px-1">
                        <span>2</span><span>10</span>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Submit button */}
            <button
              id="run-qa-btn"
              type="submit"
              disabled={isBusy}
              className="btn-primary w-full flex items-center justify-center gap-3 py-4 text-base"
              style={isBusy ? {} : { boxShadow: '0 0 30px rgba(99,102,241,0.25)' }}
            >
              {isBusy ? (
                <>
                  <Spinner size={18} className="text-white" />
                  {submitting ? 'Submitting…' : 'Running QA Test…'}
                </>
              ) : (
                <>
                  <Zap size={18} />
                  Run QA Test
                </>
              )}
            </button>
          </form>
        </GlassCard>

        {/* Rotating tip + feature chips */}
        <div className="mt-4 space-y-3">
          <div className="flex items-start gap-2 px-1">
            <Clock size={12} className="text-indigo-400 flex-shrink-0 mt-0.5" />
            <p className="text-xs text-[var(--text-muted)]">
              <span className="text-indigo-400 font-medium">Tip: </span>
              {TIPS[tipIdx]}
            </p>
          </div>
          {/* Capability chips */}
          <div className="flex flex-wrap gap-2 px-1">
            {[
              { icon: Shield, label: 'Accessibility checks' },
              { icon: Globe,  label: '3 viewport testing' },
              { icon: Zap,    label: 'JS error detection' },
              { icon: Layers, label: 'Multi-page crawl' },
              { icon: FileText, label: 'Full bug reports' },
            ].map(({ icon: Icon, label }) => (
              <span key={label} className="feature-chip">
                <Icon size={10} />
                {label}
              </span>
            ))}
          </div>
        </div>

        {/* Status Panel */}
        {(jobStatus || isRunning) && (
          <div ref={statusRef} className="mt-8 relative z-10">
            <GlassCard className="p-6" style={{ borderColor: 'rgba(99,102,241,0.2)' }}>
              <div className="flex items-start justify-between mb-5">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <div className="w-2 h-2 rounded-full bg-indigo-400 animate-pulse" />
                    <p className="text-xs font-mono text-[var(--text-muted)]">
                      JOB #{jobId}
                    </p>
                  </div>
                  <p className="text-sm text-[var(--text-secondary)] font-mono truncate max-w-xs">
                    {jobStatus?.url ?? url}
                  </p>
                </div>
                <button
                  onClick={handleCancelJob}
                  className="p-1.5 rounded-lg hover:bg-white/5 text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors"
                  aria-label="Cancel / reset"
                  title="Clear"
                >
                  <X size={16} />
                </button>
              </div>

              <StageIndicator status={jobStatus?.status} currentStage={jobStatus?.current_stage} error={error} elapsed={elapsed} onClear={clearJob} />

              {isRunning && (
                <div className="mt-4 text-center">
                  <button onClick={handleCancelJob} className="text-xs text-[#94A3B8] hover:text-[#EF4444] hover:underline transition-colors">
                    Cancel test
                  </button>
                </div>
              )}
            </GlassCard>
          </div>
        )}
      </div>
    </div>
    </div>
  )
}
