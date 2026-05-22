import React from 'react'

/** Glassmorphism card wrapper */
export function GlassCard({ children, className = '', hoverable = false, onClick, style }) {
  return (
    <div
      className={`glass ${hoverable ? 'glass-hover cursor-pointer' : ''} ${className}`}
      onClick={onClick}
      style={style}
    >
      {children}
    </div>
  )
}

/** Severity badge pill */
export function SeverityBadge({ severity, size = 'sm' }) {
  const cls = {
    critical: 'badge-critical',
    major: 'badge-major',
    minor: 'badge-minor',
  }[severity?.toLowerCase()] ?? 'badge-success'

  const sz = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-sm'

  return (
    <span className={`${cls} ${sz} rounded-full font-semibold uppercase tracking-wide inline-block`}>
      {severity}
    </span>
  )
}

/** Status badge */
export function StatusBadge({ status }) {
  const map = {
    PENDING:   { cls: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/30', dot: 'bg-yellow-400' },
    RUNNING:   { cls: 'bg-blue-500/15 text-blue-300 border-blue-500/30 animate-pulse', dot: 'bg-blue-400 animate-ping' },
    COMPLETED: { cls: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30', dot: 'bg-emerald-400' },
    FAILED:    { cls: 'bg-red-500/15 text-red-300 border-red-500/30', dot: 'bg-red-400' },
  }
  const s = map[status] ?? map.PENDING

  return (
    <span className={`inline-flex items-center gap-2 px-3 py-1 rounded-full border text-xs font-semibold ${s.cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${s.dot}`} />
      {status}
    </span>
  )
}

/** Generic stat card with animated number */
export function StatCard({ label, value, sub, icon: Icon, accent = false }) {
  return (
    <GlassCard className="p-5 flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
          {label}
        </span>
        {Icon && (
          <span className={`p-2 rounded-lg ${accent ? 'bg-indigo-500/20 text-indigo-400' : 'bg-white/5 text-[var(--text-muted)]'}`}>
            <Icon size={14} />
          </span>
        )}
      </div>
      <p className={`text-2xl font-bold font-[var(--font-heading)] ${accent ? 'gradient-text' : 'text-[var(--text-primary)]'}`}>
        {value}
      </p>
      {sub && <p className="text-xs text-[var(--text-muted)]">{sub}</p>}
    </GlassCard>
  )
}

/** Section heading */
export function SectionHeading({ children, sub }) {
  return (
    <div className="mb-6">
      <h2 className="text-xl font-bold text-[var(--text-primary)] font-[var(--font-heading)]">
        {children}
      </h2>
      {sub && <p className="mt-1 text-sm text-[var(--text-muted)]">{sub}</p>}
    </div>
  )
}

/** Empty state */
export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      {Icon && (
        <div className="mb-4 p-4 rounded-2xl bg-white/5 text-[var(--text-muted)]">
          <Icon size={32} />
        </div>
      )}
      <h3 className="text-base font-semibold text-[var(--text-secondary)] mb-2">{title}</h3>
      {description && <p className="text-sm text-[var(--text-muted)] max-w-xs">{description}</p>}
      {action && <div className="mt-6">{action}</div>}
    </div>
  )
}

/** Loading spinner */
export function Spinner({ size = 20, className = '' }) {
  return (
    <svg
      className={`animate-spin ${className}`}
      width={size} height={size}
      fill="none" viewBox="0 0 24 24"
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
    </svg>
  )
}

/** Divider */
export function Divider({ className = '' }) {
  return <hr className={`border-t border-[var(--border-color)] ${className}`} />
}

/** Code block display */
export function CodeBlock({ children }) {
  return <pre className="code-block">{children}</pre>
}

/** Filter pills group */
export function FilterPills({ options, value, onChange }) {
  return (
    <div className="flex flex-wrap gap-2">
      {options.map(opt => (
        <button
          key={opt.value}
          className={`filter-pill ${value === opt.value ? 'active' : ''}`}
          onClick={() => onChange(opt.value)}
        >
          {opt.label}
          {opt.count !== undefined && (
            <span className="ml-1.5 text-xs opacity-70">({opt.count})</span>
          )}
        </button>
      ))}
    </div>
  )
}
