import { useState, useEffect, useRef } from 'react'
import axios from 'axios'
import UrlSubmission from './components/UrlSubmission.jsx'

const API_BASE = '/api'
const POLL_INTERVAL_MS = 3000

// ---------------------------------------------------------------------------
// Status badge helper
// ---------------------------------------------------------------------------
const StatusBadge = ({ status }) => {
    const styles = {
        PENDING: 'bg-yellow-500/20 text-yellow-300 border-yellow-500/40',
        RUNNING: 'bg-blue-500/20 text-blue-300 border-blue-500/40 animate-pulse',
        COMPLETED: 'bg-green-500/20 text-green-300 border-green-500/40',
        FAILED: 'bg-red-500/20 text-red-300 border-red-500/40',
    }
    return (
        <span className={`inline-flex items-center gap-2 px-3 py-1 rounded-full border text-sm font-medium ${styles[status] ?? 'bg-gray-500/20 text-gray-300'}`}>
            {status === 'RUNNING' && <span className="w-2 h-2 rounded-full bg-blue-400 animate-ping" />}
            {status}
        </span>
    )
}

// ---------------------------------------------------------------------------
// Report section components
// ---------------------------------------------------------------------------
const SummaryCard = ({ label, value, note }) => (
    <div className="bg-gray-800/60 border border-gray-700 rounded-xl p-4 flex flex-col gap-1">
        <p className="text-xs text-gray-400 uppercase tracking-wider">{label}</p>
        <p className="text-3xl font-bold text-white">{value}</p>
        {note && <p className="text-xs text-gray-500">{note}</p>}
    </div>
)

const IssueItem = ({ issue, idx }) => {
    const colours = { critical: 'red', major: 'orange', minor: 'yellow' }
    const c = colours[issue.severity] ?? 'gray'
    return (
        <div className={`border-l-4 border-${c}-500 bg-${c}-500/10 rounded-r-lg p-3 mb-2`}>
            <div className="flex items-center gap-2 mb-1">
                <span className={`text-${c}-400 text-xs font-bold uppercase`}>{issue.severity}</span>
                <span className="text-gray-300 text-sm font-medium">{issue.type}</span>
            </div>
            <p className="text-gray-400 text-sm">{issue.description}</p>
            <p className="text-gray-500 text-xs mt-1">📍 {issue.location}</p>
        </div>
    )
}

// ---------------------------------------------------------------------------
// Report panel
// ---------------------------------------------------------------------------
const ReportPanel = ({ report }) => {
    const { summary, understanding, test_plan, issues } = report
    const allIssues = [
        ...(issues?.critical ?? []),
        ...(issues?.major ?? []),
        ...(issues?.minor ?? []),
    ]

    return (
        <div className="space-y-6 mt-6">
            {/* Summary cards */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <SummaryCard label="Page Type" value={summary?.page_type ?? '—'} />
                <SummaryCard label="Tests Planned" value={summary?.tests_planned ?? 0} />
                <SummaryCard label="Issues Found" value={summary?.issues_found ?? 0} />
                <SummaryCard
                    label="Critical / Major / Minor"
                    value={`${summary?.critical_count ?? 0} / ${summary?.major_count ?? 0} / ${summary?.minor_count ?? 0}`}
                />
            </div>

            {/* Purpose */}
            {understanding?.primary_purpose && (
                <div className="bg-indigo-500/10 border border-indigo-500/30 rounded-xl p-4">
                    <p className="text-indigo-300 text-sm font-semibold mb-1">🤖 AI Understanding</p>
                    <p className="text-gray-300 text-sm">{understanding.primary_purpose}</p>
                </div>
            )}

            {/* Test plan */}
            {test_plan && (
                <div className="bg-gray-800/60 border border-gray-700 rounded-xl p-4">
                    <h3 className="text-white font-semibold mb-3">📋 Test Plan</h3>
                    {Object.entries(test_plan).map(([cat, tests]) => (
                        tests.length > 0 && (
                            <div key={cat} className="mb-3">
                                <p className="text-indigo-400 text-xs font-bold uppercase tracking-wider mb-1">
                                    {cat.replace('_', ' ')}
                                </p>
                                <ul className="space-y-1">
                                    {tests.map((t, i) => (
                                        <li key={i} className="text-gray-400 text-sm flex gap-2">
                                            <span className="text-indigo-500">›</span> {t}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )
                    ))}
                </div>
            )}

            {/* Issues */}
            <div className="bg-gray-800/60 border border-gray-700 rounded-xl p-4">
                <h3 className="text-white font-semibold mb-3">🐛 Visual Issues Detected</h3>
                {allIssues.length === 0 ? (
                    <p className="text-green-400 text-sm">✅ No visual bugs found!</p>
                ) : (
                    allIssues.map((issue, idx) => <IssueItem key={idx} issue={issue} idx={idx} />)
                )}
            </div>
        </div>
    )
}

// ---------------------------------------------------------------------------
// Main App
// ---------------------------------------------------------------------------
export default function App() {
    const [url, setUrl] = useState('')
    const [jobId, setJobId] = useState(null)
    const [jobData, setJobData] = useState(null)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState(null)
    const pollRef = useRef(null)

    // ---- polling ----
    const startPolling = (id) => {
        pollRef.current = setInterval(async () => {
            try {
                const { data } = await axios.get(`${API_BASE}/test/${id}/status`)
                setJobData(data)
                if (data.status === 'COMPLETED' || data.status === 'FAILED') {
                    clearInterval(pollRef.current)
                }
            } catch (err) {
                console.error('Poll error', err)
            }
        }, POLL_INTERVAL_MS)
    }

    useEffect(() => () => clearInterval(pollRef.current), [])

    // ---- submit ----
    const handleSubmit = async (submittedUrl) => {
        setUrl(submittedUrl)
        setError(null)
        setJobData(null)
        setJobId(null)
        setLoading(true)
        clearInterval(pollRef.current)

        try {
            const { data } = await axios.post(`${API_BASE}/test/submit`, { url: submittedUrl })
            setJobId(data.job_id)
            startPolling(data.job_id)
        } catch (err) {
            setError(err.response?.data?.detail ?? err.message ?? 'Submission failed.')
        } finally {
            setLoading(false)
        }
    }

    const isRunning = jobData?.status === 'RUNNING' || jobData?.status === 'PENDING'

    return (
        <div className="min-h-screen bg-gradient-to-br from-gray-950 via-gray-900 to-indigo-950 text-gray-100">
            {/* Hero header */}
            <header className="border-b border-gray-800 bg-gray-950/60 backdrop-blur sticky top-0 z-10">
                <div className="max-w-5xl mx-auto px-6 py-4 flex items-center gap-3">
                    <div className="w-8 h-8 bg-indigo-600 rounded-lg flex items-center justify-center font-bold text-white text-sm">W</div>
                    <span className="font-bold text-lg tracking-tight">WebSpector</span>
                    <span className="text-gray-500 text-sm ml-2 hidden sm:inline">AI-Powered QA</span>
                </div>
            </header>

            <main className="max-w-5xl mx-auto px-6 py-12">
                {/* Tagline */}
                <div className="text-center mb-12">
                    <h1 className="text-4xl md:text-5xl font-extrabold bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent mb-4">
                        Autonomous Website QA
                    </h1>
                    <p className="text-gray-400 text-lg max-w-xl mx-auto">
                        Submit any URL and let the AI agent observe, understand, and audit your site — powered by GPT-4o vision and Playwright.
                    </p>
                </div>

                {/* Submission form */}
                <UrlSubmission onSubmit={handleSubmit} loading={loading || isRunning} />

                {/* Error */}
                {error && (
                    <div className="mt-6 bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-300 text-sm">
                        ⚠️ {error}
                    </div>
                )}

                {/* Status panel */}
                {jobData && (
                    <div className="mt-8 bg-gray-800/40 border border-gray-700 rounded-2xl p-6">
                        <div className="flex items-center justify-between flex-wrap gap-3 mb-2">
                            <div>
                                <p className="text-xs text-gray-500 uppercase tracking-wider">Job #{jobId}</p>
                                <p className="text-gray-300 text-sm truncate max-w-xs mt-0.5">{jobData.url}</p>
                            </div>
                            <StatusBadge status={jobData.status} />
                        </div>

                        {isRunning && (
                            <div className="mt-4 text-sm text-blue-300 animate-pulse">
                                🤖 Agent is analysing the website… this may take 30–60 seconds.
                            </div>
                        )}

                        {jobData.status === 'FAILED' && (
                            <div className="mt-4 bg-red-500/10 border border-red-500/30 rounded-lg p-3 text-red-300 text-sm">
                                ❌ {jobData.error_message ?? 'Unknown error occurred.'}
                            </div>
                        )}

                        {jobData.status === 'COMPLETED' && jobData.report_data && (
                            <ReportPanel report={jobData.report_data} />
                        )}
                    </div>
                )}
            </main>
        </div>
    )
}
