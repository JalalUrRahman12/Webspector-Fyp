import { useState, useEffect, useRef, useCallback } from 'react'
import { getJobStatus, getJobReport, saveJobToHistory } from './useApi'

const POLL_INTERVAL = 3000

/**
 * useTestJob — manages submission lifecycle, polling, and report fetching
 * Returns: { jobId, jobStatus, report, isRunning, submitJob, reset }
 */
export function useTestJob(onToast) {
  const [jobId, setJobId] = useState(null)
  const [jobStatus, setJobStatus] = useState(null)
  const [report, setReport] = useState(null)
  const [isRunning, setIsRunning] = useState(false)
  const pollRef = useRef(null)

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const fetchReport = useCallback(async (id) => {
    try {
      const data = await getJobReport(id)
      setReport(data)
      saveJobToHistory({
        id,
        url: data.url_tested ?? jobStatus?.url,
        status: 'COMPLETED',
        created_at: data.created_at ?? new Date().toISOString(),
        completed_at: data.completed_at ?? new Date().toISOString(),
        bugs_count: data.summary?.bugs_found ?? 0,
        pages_tested: data.summary?.pages_tested ?? 1,
      })
    } catch (err) {
      onToast?.('error', 'Failed to load report: ' + (err.message ?? 'Unknown error'))
    }
  }, [onToast, jobStatus])

  const startPolling = useCallback((id) => {
    pollRef.current = setInterval(async () => {
      try {
        const data = await getJobStatus(id)
        setJobStatus(data)
        if (data.status === 'COMPLETED') {
          stopPolling()
          setIsRunning(false)
          await fetchReport(id)
          onToast?.('success', 'Test completed! Report is ready.')
        } else if (data.status === 'FAILED') {
          stopPolling()
          setIsRunning(false)
          onToast?.('error', 'Test failed: ' + (data.error_message ?? 'Unknown error'))
          saveJobToHistory({
            id,
            url: data.url,
            status: 'FAILED',
            created_at: data.created_at ?? new Date().toISOString(),
            bugs_count: 0,
          })
        }
      } catch (err) {
        console.error('Poll error:', err)
      }
    }, POLL_INTERVAL)
  }, [stopPolling, fetchReport, onToast])

  const startJob = useCallback((id, initialStatus) => {
    stopPolling()
    setJobId(id)
    setJobStatus(initialStatus)
    setReport(null)
    setIsRunning(true)
    startPolling(id)
  }, [stopPolling, startPolling])

  const reset = useCallback(() => {
    stopPolling()
    setJobId(null)
    setJobStatus(null)
    setReport(null)
    setIsRunning(false)
  }, [stopPolling])

  useEffect(() => () => stopPolling(), [stopPolling])

  return { jobId, jobStatus, report, isRunning, startJob, reset }
}
