import React, { useEffect, useState, useRef } from 'react'
import {
  Settings as SettingsIcon, Globe, Cpu, Zap, Shield,
  RefreshCw, CheckCircle, XCircle, Info
} from 'lucide-react'
import { GlassCard } from '../components/ui/GlassCard'
import { checkHealth } from '../hooks/useApi'

function SettingsGroup({ title, children }) {
  return (
    <div className="mb-8">
      <h2
        className="text-xs font-bold uppercase tracking-widest text-[var(--text-muted)] mb-4 px-1"
      >
        {title}
      </h2>
      <GlassCard className="overflow-hidden divide-y divide-[var(--border-color)]">
        {children}
      </GlassCard>
    </div>
  )
}

function SettingsRow({ icon: Icon, label, value, color = '#6366F1', children }) {
  return (
    <div className="flex items-center justify-between px-5 py-4 gap-4">
      <div className="flex items-center gap-3">
        <div
          className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
          style={{ background: `${color}18`, border: `1px solid ${color}30` }}
        >
          <Icon size={15} style={{ color }} />
        </div>
        <div>
          <p className="text-sm font-medium text-[var(--text-primary)]">{label}</p>
          {value && <p className="text-xs text-[var(--text-muted)] mt-0.5">{value}</p>}
        </div>
      </div>
      {children && <div className="flex-shrink-0">{children}</div>}
    </div>
  )
}

function StatusDot({ ok }) {
  if (ok === null) return <div className="w-2 h-2 rounded-full bg-gray-500" />
  return (
    <div className="relative">
      <div className={`w-2 h-2 rounded-full ${ok ? 'bg-emerald-400' : 'bg-red-400'}`} />
      {ok && <div className="absolute inset-0 w-2 h-2 rounded-full bg-emerald-400 animate-ping opacity-50" />}
    </div>
  )
}

export default function Settings({ onToast }) {
  const [health, setHealth]       = useState(null)
  const [checking, setChecking]   = useState(false)
  const [defaultAi, setDefaultAi] = useState(
    () => localStorage.getItem('ws_default_ai') ?? 'gemini'
  )
  const hasChecked = useRef(false)
  const lastStatus = useRef(localStorage.getItem('ws_last_api_status') ?? null)

  const checkApi = async (showToast = true) => {
    setChecking(true)
    try {
      const data = await checkHealth()
      setHealth(data)
      const wasOffline = lastStatus.current === 'offline' || lastStatus.current === null
      lastStatus.current = 'online'
      localStorage.setItem('ws_last_api_status', 'online')
      // Only toast if it was previously offline (state change) or first-ever check
      if (showToast && wasOffline) {
        onToast?.('success', 'Backend is online')
      }
    } catch {
      setHealth({ status: 'offline' })
      lastStatus.current = 'offline'
      localStorage.setItem('ws_last_api_status', 'offline')
      if (showToast) onToast?.('error', 'Cannot reach backend')
    } finally {
      setChecking(false)
    }
  }

  useEffect(() => {
    if (hasChecked.current) return
    hasChecked.current = true
    checkApi(true) // silent=false: toast only if status changed
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const isOnline = health?.status === 'ok' || health?.status === 'online' || health?.status === 'healthy'

  const handleDefaultAiChange = (val) => {
    setDefaultAi(val)
    localStorage.setItem('ws_default_ai', val)
    onToast?.('success', `Default AI set to ${val === 'gemini' ? 'Gemini' : 'Claude'}`)
  }

  const clearHistory = () => {
    localStorage.removeItem('webspector_history')
    onToast?.('success', 'Local history cleared')
  }

  return (
    <div className="max-w-2xl mx-auto px-5 sm:px-6 py-10">
      {/* Header */}
      <div className="flex items-center gap-3 mb-10">
        <div className="w-9 h-9 rounded-xl animated-gradient flex items-center justify-center">
          <SettingsIcon size={17} className="text-white" />
        </div>
        <div>
          <h1
            className="text-xl font-bold text-[var(--text-primary)]"
            style={{ fontFamily: 'var(--font-heading)' }}
          >
            Settings
          </h1>
          <p className="text-xs text-[var(--text-muted)]">
            Platform configuration and diagnostics
          </p>
        </div>
      </div>

      {/* ── Backend Status ── */}
      <SettingsGroup title="Backend">
        <SettingsRow
          icon={Globe}
          label="API Endpoint"
          value="http://localhost:8000"
          color="#6366F1"
        >
          <span className="font-mono text-xs text-[var(--text-muted)]">/api</span>
        </SettingsRow>

        <SettingsRow
          icon={Cpu}
          label="Backend Status"
          value={
            health
              ? (isOnline ? `Online · ${health.ai_provider ?? '—'}` : 'Offline')
              : 'Checking…'
          }
          color={isOnline ? '#10B981' : '#EF4444'}
        >
          <div className="flex items-center gap-3">
            <StatusDot ok={health ? isOnline : null} />
            <button
              className="btn-ghost px-3 py-1.5 text-xs flex items-center gap-1.5"
              onClick={checkApi}
              disabled={checking}
            >
              <RefreshCw size={12} className={checking ? 'animate-spin' : ''} />
              {checking ? 'Checking…' : 'Refresh'}
            </button>
          </div>
        </SettingsRow>

        {health && (
          <SettingsRow
            icon={Shield}
            label="API Version"
            value={health.version ?? '—'}
            color="#8B5CF6"
          >
            {isOnline ? (
              <span className="badge-success px-2 py-0.5 rounded-full text-xs flex items-center gap-1">
                <CheckCircle size={10} /> Healthy
              </span>
            ) : (
              <span className="badge-critical px-2 py-0.5 rounded-full text-xs flex items-center gap-1">
                <XCircle size={10} /> Down
              </span>
            )}
          </SettingsRow>
        )}
      </SettingsGroup>

      {/* ── AI Preferences ── */}
      <SettingsGroup title="AI Preferences">
        <div className="px-5 py-4">
          <p className="text-sm font-medium text-[var(--text-primary)] mb-3">
            Default AI Model
          </p>
          <div className="grid grid-cols-2 gap-3">
            {[
              { value: 'gemini', label: 'Gemini', sub: 'Fast', color: '#6366F1', icon: Zap },
              { value: 'anthropic', label: 'Claude', sub: 'Accurate', color: '#8B5CF6', icon: Shield },
            ].map(opt => {
              const Icon = opt.icon
              const active = defaultAi === opt.value
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => handleDefaultAiChange(opt.value)}
                  className="p-4 rounded-xl border text-left transition-all"
                  style={{
                    borderColor: active ? `${opt.color}60` : 'var(--border-color)',
                    background: active ? `${opt.color}12` : 'transparent',
                  }}
                >
                  <Icon size={16} className="mb-2" style={{ color: active ? opt.color : 'var(--text-muted)' }} />
                  <p className="text-sm font-bold" style={{ color: active ? opt.color : 'var(--text-secondary)' }}>
                    {opt.label}
                    <span className="ml-1.5 text-xs font-normal opacity-70">— {opt.sub}</span>
                  </p>
                </button>
              )
            })}
          </div>
          <p className="text-xs text-[var(--text-muted)] mt-3 flex items-center gap-1.5">
            <Info size={11} />
            This is saved locally. You can override it per test.
          </p>
        </div>
      </SettingsGroup>

      {/* ── Data ── */}
      <SettingsGroup title="Local Data">
        <SettingsRow
          icon={Cpu}
          label="Local History Cache"
          value="Stores last 50 test jobs in your browser"
          color="#F59E0B"
        >
          <button
            className="btn-ghost px-3 py-1.5 text-xs text-red-400 border-red-500/20 hover:border-red-500/40 hover:bg-red-500/5"
            onClick={clearHistory}
          >
            Clear History
          </button>
        </SettingsRow>
      </SettingsGroup>

      {/* ── About ── */}
      <SettingsGroup title="About">
        <SettingsRow icon={Zap} label="WebSpector" value="AI-Powered Agentic Website QA" color="#6366F1" />
        <SettingsRow icon={Shield} label="Version" value="1.0.0 — University Open House 2026" color="#8B5CF6" />
        <SettingsRow icon={Globe} label="Backend" value="FastAPI + Playwright + LangChain" color="#10B981" />
      </SettingsGroup>
    </div>
  )
}
