import React, { createContext, useContext, useState, useCallback } from 'react'

const ActiveJobContext = createContext(null)
const LS_KEY = 'webspector_active_job'

export function ActiveJobProvider({ children, onToast }) {
  const [activeJob, setActiveJob] = useState(() => {
    try {
      const saved = localStorage.getItem(LS_KEY)
      return saved ? JSON.parse(saved) : null
    } catch { return null }
  })

  const clearJob = useCallback(() => {
    setActiveJob(null)
    localStorage.removeItem(LS_KEY)
  }, [])

  const updateProgress = useCallback((stage, progress) => {
    setActiveJob(prev => {
      if (!prev) return prev
      const next = { ...prev, currentStage: stage, progress }
      try { localStorage.setItem(LS_KEY, JSON.stringify(next)) } catch {}
      return next
    })
  }, [])

  const updateJob = useCallback((patch) => {
    setActiveJob(prev => {
      if (!prev) return prev
      const next = { ...prev, ...patch }
      try { localStorage.setItem(LS_KEY, JSON.stringify(next)) } catch {}
      return next
    })
  }, [])

  const startJob = useCallback((jobId, url, initialMeta = {}) => {
    const job = { jobId, url, status: 'PENDING', startedAt: new Date().toISOString(), ...initialMeta }
    setActiveJob(job)
    try { localStorage.setItem(LS_KEY, JSON.stringify(job)) } catch {}
  }, [])

  const isRunning = activeJob && activeJob.status !== 'COMPLETED' && activeJob.status !== 'FAILED'

  return (
    <ActiveJobContext.Provider value={{ activeJob, isRunning, startJob, clearJob, updateJob, updateProgress }}>
      {children}
    </ActiveJobContext.Provider>
  )
}

export const useActiveJob = () => useContext(ActiveJobContext)
