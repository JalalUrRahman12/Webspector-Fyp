import React, { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import Sidebar from './components/layout/Sidebar'
import Landing   from './pages/Landing'
import DashboardOverview from './pages/DashboardOverview'
import NewTest   from './pages/Dashboard'
import Report    from './pages/Report'
import History   from './pages/History'
import Settings  from './pages/Settings'
import { ToastProvider, useToast } from './components/ui/Toast'
import { ActiveJobProvider } from './context/ActiveJobContext'
import { seedDemoHistory } from './hooks/useApi'

import { AuthProvider } from './context/AuthContext'
import { ProtectedRoute } from './components/ProtectedRoute'
import Auth          from './pages/Auth'

// Page transition wrapper
const pageVariants = {
  initial: { opacity: 0, y: 12 },
  animate: { opacity: 1, y: 0, transition: { duration: 0.3, ease: 'easeOut' } },
  exit:    { opacity: 0, y: -8,  transition: { duration: 0.2, ease: 'easeIn'  } },
}

function AnimatedRoutes({ onToast }) {
  const location = useLocation()
  return (
    <AnimatePresence mode="wait">
      <motion.div key={location.pathname} {...pageVariants} style={{ minHeight: '100vh' }}>
        <Routes location={location}>
          <Route path="/"               element={<Landing />} />
          <Route path="/login"          element={<Auth />} />
          <Route path="/dashboard"      element={<ProtectedRoute><DashboardOverview onToast={onToast} /></ProtectedRoute>} />
          <Route path="/test"           element={<ProtectedRoute><NewTest onToast={onToast} /></ProtectedRoute>} />
          <Route path="/report/:jobId"  element={<ProtectedRoute><Report onToast={onToast} /></ProtectedRoute>} />
          <Route path="/history"        element={<ProtectedRoute><History onToast={onToast} /></ProtectedRoute>} />
          <Route path="/settings"       element={<ProtectedRoute><Settings onToast={onToast} /></ProtectedRoute>} />
          <Route path="*"               element={<Navigate to="/" replace />} />
        </Routes>
      </motion.div>
    </AnimatePresence>
  )
}

function AppShell() {
  const [collapsed, setCollapsed] = useState(false)
  const location = useLocation()
  const onToast = useToast()

  const isFullscreen = location.pathname === '/' || location.pathname === '/login'
  const sidebarWidth = isFullscreen ? 0 : (collapsed ? 52 : 260)

  return (
    <ActiveJobProvider onToast={onToast}>
      <div className="flex min-h-screen" style={{ background: 'var(--bg-primary)' }}>
        {/* Sidebar — hidden on landing/login */}
        {!isFullscreen && (
          <Sidebar collapsed={collapsed} onToggle={() => setCollapsed(c => !c)} />
        )}

        {/* Main content */}
        <main
          className="flex-1 min-w-0 overflow-y-auto"
          style={{
            marginLeft: sidebarWidth,
            transition: 'margin-left 0.25s cubic-bezier(0.4,0,0.2,1)',
          }}
        >
          <AnimatedRoutes onToast={onToast} />
        </main>
      </div>
    </ActiveJobProvider>
  )
}

export default function App() {
  // Seed demo history on first load so History looks populated during demos
  useEffect(() => { seedDemoHistory() }, [])

  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <AppShell />
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
