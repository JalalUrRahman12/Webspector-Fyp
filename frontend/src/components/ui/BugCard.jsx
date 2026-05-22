import React, { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { ChevronRight, ExternalLink, Lightbulb, List, FileText, Code2 } from 'lucide-react'
import { SeverityBadge, CodeBlock } from './GlassCard'
import { getTestLabel } from '../../utils/reportHelpers'

const SEVERITY_STYLES = {
  critical: {
    border: '#EF4444',
    bg: 'rgba(239,68,68,0.04)',
    glow: 'rgba(239,68,68,0.15)',
  },
  major: {
    border: '#F59E0B',
    bg: 'rgba(245,158,11,0.04)',
    glow: 'rgba(245,158,11,0.12)',
  },
  minor: {
    border: '#EAB308',
    bg: 'rgba(234,179,8,0.03)',
    glow: 'rgba(234,179,8,0.08)',
  },
}

function SectionLabel({ icon: Icon, children }) {
  return (
    <div className="flex items-center gap-2 mb-2">
      <Icon size={12} className="text-[var(--text-muted)]" />
      <p className="text-[11px] font-bold uppercase tracking-widest text-[var(--text-muted)]">
        {children}
      </p>
    </div>
  )
}

export default function BugCard({ bug }) {
  const [expanded, setExpanded] = useState(false)

  const sev = bug.severity?.toLowerCase() ?? 'minor'
  const style = SEVERITY_STYLES[sev] ?? SEVERITY_STYLES.minor
  const confidencePct = typeof bug.confidence === 'number' ? bug.confidence : 75

  const confidenceColor =
    confidencePct >= 80 ? '#EF4444' :
    confidencePct >= 60 ? '#F59E0B' : '#6366F1'

  return (
    <div
      className="overflow-hidden cursor-pointer select-none"
      style={{
        borderRadius: 14,
        border: '1px solid var(--border-color)',
        borderLeft: `4px solid ${style.border}`,
        background: expanded ? style.bg : 'var(--bg-card)',
        backdropFilter: 'blur(20px)',
        transition: 'background 0.2s ease, box-shadow 0.2s ease',
        boxShadow: expanded ? `0 8px 30px ${style.glow}` : 'none',
      }}
      onClick={() => setExpanded(e => !e)}
    >
      {/* Header */}
      <div className="p-4 flex items-start gap-3">
        {/* Chevron */}
        <motion.div
          animate={{ rotate: expanded ? 90 : 0 }}
          transition={{ duration: 0.18, ease: 'easeOut' }}
          className="mt-1 flex-shrink-0"
          style={{ color: 'var(--text-muted)' }}
        >
          <ChevronRight size={16} />
        </motion.div>

        {/* Main content */}
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1.5">
            {/* Bug ID */}
            <span
              className="font-mono text-[11px] px-2 py-0.5 rounded"
              style={{ background: 'rgba(255,255,255,0.06)', color: 'var(--text-muted)' }}
            >
              {bug.displayNumber !== undefined ? `#b${bug.displayNumber}` : `#${bug.bug_id ?? '—'}`}
            </span>
            <SeverityBadge severity={bug.severity} />
            {bug.category && (
              <span
                className="hidden sm:inline text-[11px] px-2 py-0.5 rounded font-medium"
                style={{ background: 'rgba(99,102,241,0.12)', color: '#818CF8', border: '1px solid rgba(99,102,241,0.2)' }}
              >
                {bug.category}
              </span>
            )}
          </div>

          <h3
            className="text-sm font-semibold leading-snug"
            style={{ color: 'var(--text-primary)' }}
          >
            {bug.title}
          </h3>

          {bug.found_on_page && (
            <a
              href={bug.found_on_page}
              target="_blank"
              rel="noreferrer"
              onClick={e => e.stopPropagation()}
              className="inline-flex items-center gap-1 text-xs mt-1 transition-colors"
              style={{ color: '#818CF8' }}
            >
              <ExternalLink size={10} />
              {bug.found_on_page}
            </a>
          )}
        </div>

        {/* Confidence meter */}
        <div className="flex-shrink-0 text-right ml-2">
          <span
            className="text-xs font-mono font-bold"
            style={{ color: confidenceColor }}
          >
            {confidencePct}%
          </span>
          <div
            className="w-16 mt-1 rounded-full overflow-hidden"
            style={{ background: 'rgba(255,255,255,0.06)', height: 4 }}
          >
            <div
              className="h-full rounded-full transition-all duration-500"
              style={{ width: `${confidencePct}%`, background: confidenceColor }}
            />
          </div>
          <span className="text-[10px]" style={{ color: 'var(--text-muted)' }}>
            confidence
          </span>
        </div>
      </div>

      {/* Expandable body — Framer Motion height animation */}
      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
            style={{ overflow: 'hidden' }}
          >
            <div
              className="px-5 pb-5 pt-0 space-y-5"
              style={{ borderTop: '1px solid var(--border-color)' }}
              onClick={e => e.stopPropagation()}
            >
              {/* Description */}
              {bug.description && (
                <div className="pt-4">
                  <SectionLabel icon={FileText}>Description</SectionLabel>
                  <p
                    className="text-sm leading-relaxed"
                    style={{ color: 'var(--text-secondary)' }}
                  >
                    {bug.description}
                  </p>
                </div>
              )}

              {/* Evidence */}
              {bug.evidence && (
                <div>
                  <SectionLabel icon={Code2}>Evidence</SectionLabel>
                  <CodeBlock>{bug.evidence}</CodeBlock>
                </div>
              )}

              {/* Reproduction steps */}
              {bug.reproduction_steps?.length > 0 && (
                <div>
                  <SectionLabel icon={List}>Reproduction Steps</SectionLabel>
                  <ol className="space-y-2">
                    {bug.reproduction_steps.map((step, i) => (
                      <li
                        key={i}
                        className="text-sm flex gap-3 items-start"
                        style={{ color: 'var(--text-secondary)' }}
                      >
                        <span
                          className="flex-shrink-0 w-5 h-5 rounded-full text-xs flex items-center justify-center font-bold mt-0.5"
                          style={{ background: 'rgba(99,102,241,0.18)', color: '#818CF8' }}
                        >
                          {i + 1}
                        </span>
                        {step}
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              {/* Suggested fix */}
              {bug.suggested_fix && (
                <div
                  className="rounded-xl p-4"
                  style={{
                    background: 'rgba(16,185,129,0.06)',
                    border: '1px solid rgba(16,185,129,0.2)',
                  }}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <Lightbulb size={13} className="text-emerald-400" />
                    <p className="text-xs font-bold uppercase tracking-widest text-emerald-400">
                      Suggested Fix
                    </p>
                  </div>
                  <p
                    className="text-sm leading-relaxed"
                    style={{ color: 'rgba(167,243,208,0.9)' }}
                  >
                    {bug.suggested_fix}
                  </p>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
