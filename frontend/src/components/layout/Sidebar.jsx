import React, { useState, useEffect, useCallback } from 'react'
import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Plus, History, Settings,
  PanelLeftClose, PanelLeftOpen, Zap, Home, Activity, LogOut
} from 'lucide-react'
import { checkHealth } from '../../hooks/useApi'
import { useActiveJob } from '../../context/ActiveJobContext'
import { useAuth } from '../../context/AuthContext'

const NAV_ITEMS = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/test',      icon: Plus,            label: 'New Test'  },
  { to: '/history',   icon: History,         label: 'History'   },
  { to: '/settings',  icon: Settings,        label: 'Settings'  },
]

// Tooltip wrapper for collapsed mode
function NavTooltip({ label, children, collapsed }) {
  if (!collapsed) return children
  return (
    <div className="relative group/tip flex w-full justify-center">
      {children}
      <div
        className="pointer-events-none absolute left-[56px] top-1/2 -translate-y-1/2 px-2.5 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap opacity-0 group-hover/tip:opacity-100 transition-opacity z-[100]"
        style={{
          background: '#1E1E2E',
          border: '1px solid rgba(255,255,255,0.1)',
          color: '#F8FAFC',
          boxShadow: '0 4px 12px rgba(0,0,0,0.5)',
        }}
      >
        {label}
      </div>
    </div>
  )
}

export default function Sidebar({ collapsed, onToggle }) {
  const [healthy, setHealthy]       = useState(null)
  const [aiProvider, setAiProvider] = useState('—')
  const location    = useLocation()
  const navigate    = useNavigate()
  const { activeJob, isRunning, clearJob } = useActiveJob()
  const { user, signOut } = useAuth()

  const checkApi = useCallback(async () => {
    try {
      const h = await checkHealth()
      setHealthy(true)
      setAiProvider(localStorage.getItem('ws_default_ai') || 'gemini')
    } catch {
      setHealthy(false)
    }
  }, [])

  useEffect(() => {
    checkApi()
    const t = setInterval(checkApi, 30000)
    return () => clearInterval(t)
  }, [checkApi])

  // Update provider on navigation so settings changes reflect immediately
  useEffect(() => {
    setAiProvider(localStorage.getItem('ws_default_ai') || 'gemini')
  }, [location.pathname])

  // Clear failed jobs after 5 seconds
  useEffect(() => {
    if (activeJob?.status === 'FAILED') {
      const wait = setTimeout(() => {
        if (clearJob) clearJob()
      }, 5000)
      return () => clearTimeout(wait)
    }
  }, [activeJob?.status, clearJob])

  return (
    <>
      {/* ── Desktop sidebar ── */}
      <div
        className="fixed left-0 top-0 bottom-0 z-40 hidden md:flex"
        style={{
          width: collapsed ? 52 : 260,
          transition: 'width 250ms ease',
          overflow: 'hidden',
        }}
        aria-hidden={collapsed}
      >
        <aside
          className="sidebar flex-1 flex flex-col w-full h-full relative"
          style={{ width: collapsed ? 52 : 260, transition: 'width 250ms ease' }}
          role="navigation"
          aria-label="Main navigation"
        >
          {/* Header — Logo + Toggle */}
          <div className={`flex items-center ${collapsed ? 'justify-center p-3' : 'justify-between px-4 py-3'} mb-2 border-b border-[var(--border-color)]`}>
            {!collapsed && (
              <button
                className="flex items-center gap-3 hover:opacity-80 transition-opacity"
                onClick={() => navigate('/')}
                aria-label="Go to home page"
              >
                <div className="w-8 h-8 rounded-xl animated-gradient flex items-center justify-center flex-shrink-0">
                  <Zap size={15} className="text-white" />
                </div>
                <span
                  className="font-bold text-sm text-[var(--text-primary)] block leading-tight"
                  style={{ fontFamily: 'var(--font-heading)' }}
                >
                  WebSpector
                </span>
              </button>
            )}

            {/* Toggle button */}
            <NavTooltip label={collapsed ? 'Expand sidebar' : ''} collapsed={collapsed}>
              <button
                className="sidebar-inside-toggle"
                onClick={onToggle}
                aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              >
                {collapsed ? <PanelLeftOpen size={20} /> : <PanelLeftClose size={20} />}
              </button>
            </NavTooltip>
          </div>

          {/* Nav items */}
          <nav className="flex-1 px-3 py-2 space-y-1 overflow-y-auto" aria-label="Site navigation">
            {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
              <NavTooltip key={to} label={label} collapsed={collapsed}>
                <NavLink
                  to={to}
                  className={({ isActive }) => `nav-item ${isActive ? 'active' : ''} ${collapsed ? 'justify-center px-0 w-10 mx-auto' : ''}`}
                  aria-label={label}
                >
                  <Icon size={18} className="flex-shrink-0" />
                  <span style={{
                    opacity: collapsed ? 0 : 1,
                    maxWidth: collapsed ? 0 : 200,
                    overflow: 'hidden',
                    whiteSpace: 'nowrap',
                    transition: 'opacity 150ms ease, max-width 250ms ease',
                  }}>
                    {label}
                  </span>
                </NavLink>
              </NavTooltip>
            ))}
          </nav>

          {/* Active test indicator */}
          {activeJob && (
            <div className={`flex-shrink-0 pb-2 ${collapsed ? 'px-1 flex justify-center' : 'px-3'}`}>
              <NavTooltip label={isRunning ? 'Test running — click to view' : (activeJob.status === 'FAILED' ? 'Test failed' : 'Test complete — click to view')} collapsed={collapsed}>
                <button
                  onClick={() => navigate('/test')}
                  className={`rounded-xl transition-colors hover:bg-white/[0.04] ${collapsed ? 'w-10 h-10 flex items-center justify-center' : 'w-full px-3 py-2.5 text-left'}`}
                  style={{
                    background: isRunning ? 'rgba(99,102,241,0.07)' : (activeJob.status === 'FAILED' ? 'rgba(239,68,68,0.07)' : 'rgba(16,185,129,0.07)'),
                    border: `1px solid ${isRunning ? 'rgba(99,102,241,0.2)' : (activeJob.status === 'FAILED' ? 'rgba(239,68,68,0.2)' : 'rgba(16,185,129,0.2)')}`,
                  }}
                >
                  <div className="flex items-center gap-2">
                    <div className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${isRunning ? 'bg-indigo-400 animate-pulse' : (activeJob.status === 'FAILED' ? 'bg-red-400' : 'bg-emerald-400')}`} />
                    {!collapsed && (
                      <div className="overflow-hidden min-w-0">
                        <p className="text-[11px] font-semibold whitespace-nowrap" style={{ color: isRunning ? '#818CF8' : (activeJob.status === 'FAILED' ? '#F87171' : '#6EE7B7') }}>
                          {isRunning ? 'Testing…' : (activeJob.status === 'FAILED' ? 'Test failed' : 'Done!')}
                        </p>
                        <p className="text-[10px] text-[var(--text-muted)] truncate font-mono">
                          {activeJob.url?.replace('https://', '').replace('http://', '')}
                        </p>
                      </div>
                    )}
                  </div>
                </button>
              </NavTooltip>
            </div>
          )}

          {/* API Status + User Profile */}
          <div className={`border-t border-[var(--border-color)] flex-shrink-0 ${collapsed ? 'flex flex-col items-center gap-3 py-3' : 'p-3 space-y-2'}`}>
            {/* API dot */}
            {collapsed ? (
              <NavTooltip label={`API ${healthy === true ? 'online' : 'offline'}`} collapsed={collapsed}>
                <div className={`w-2.5 h-2.5 rounded-full ${healthy === true ? 'bg-emerald-400' : healthy === false ? 'bg-red-400' : 'bg-gray-500'}`} />
              </NavTooltip>
            ) : (
              <div
                className="flex items-center gap-2.5 px-2 py-2 rounded-xl"
                style={{
                  background: healthy === true ? 'rgba(16,185,129,0.06)' : healthy === false ? 'rgba(239,68,68,0.06)' : 'transparent',
                }}
              >
                <div className="relative flex-shrink-0">
                  <div className={`w-2 h-2 rounded-full ${healthy === true ? 'bg-emerald-400' : healthy === false ? 'bg-red-400' : 'bg-gray-500'}`} />
                  {healthy === true && <div className="absolute inset-0 w-2 h-2 rounded-full bg-emerald-400 animate-ping opacity-40" />}
                </div>
                <div className="overflow-hidden">
                  <p className="text-xs font-medium text-[var(--text-secondary)] whitespace-nowrap">
                    {healthy === true ? 'API Online' : healthy === false ? 'API Offline' : 'Checking…'}
                  </p>
                  {healthy === true && (
                    <p className="text-[10px] text-[var(--text-muted)] whitespace-nowrap">{aiProvider}</p>
                  )}
                </div>
              </div>
            )}

            {/* User Profile / Logout */}
             {collapsed ? (
              <>
                <NavTooltip label="Sign Out" collapsed={collapsed}>
                  <button
                    onClick={signOut}
                    className="w-10 h-10 flex items-center justify-center rounded-lg hover:bg-white/[0.05] text-[var(--text-muted)] hover:text-red-400 transition-colors"
                  >
                    <LogOut size={16} />
                  </button>
                </NavTooltip>
                 <NavTooltip label="Home" collapsed={collapsed}>
                  <button
                    onClick={() => navigate('/')}
                    className="w-10 h-10 flex items-center justify-center rounded-lg hover:bg-white/[0.05] text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors"
                  >
                    <Home size={16} />
                  </button>
                </NavTooltip>
              </>
            ) : (
              <div className="pt-2 border-t border-white/[0.05]">
                 <div className="px-2 pb-2">
                    <p className="text-[11px] text-[var(--text-muted)] truncate">{user?.email}</p>
                 </div>
                 <div className="flex gap-1">
                    <button
                      onClick={() => navigate('/')}
                      className="flex-1 flex justify-center items-center gap-1.5 py-1.5 rounded-lg hover:bg-white/[0.04] text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors text-[11px]"
                    >
                      <Home size={12} />
                      <span>Home</span>
                    </button>
                    <button
                      onClick={signOut}
                      className="flex-1 flex justify-center items-center gap-1.5 py-1.5 rounded-lg hover:bg-white/[0.04] text-[var(--text-muted)] hover:text-red-400 transition-colors text-[11px]"
                    >
                      <LogOut size={12} />
                      <span>Log Out</span>
                    </button>
                 </div>
              </div>
            )}
          </div>
        </aside>
      </div>

      {/* ── Mobile bottom nav ── */}
      <nav
        className="md:hidden fixed bottom-0 left-0 right-0 z-50 flex items-center justify-around px-2 py-2"
        style={{
          background: 'rgba(10,10,10,0.95)',
          backdropFilter: 'blur(20px)',
          borderTop: '1px solid var(--border-color)',
        }}
        aria-label="Mobile navigation"
      >
        {[...NAV_ITEMS, { to: '/', icon: Home, label: 'Home' }].map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex flex-col items-center gap-1 px-3 py-1.5 rounded-xl transition-all ${
                isActive ? 'text-indigo-400' : 'text-[var(--text-muted)]'
              }`
            }
            aria-label={label}
          >
            <Icon size={20} />
            <span className="text-[10px] font-medium">{label}</span>
          </NavLink>
        ))}
      </nav>
    </>
  )
}
