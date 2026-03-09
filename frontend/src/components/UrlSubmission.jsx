import { useState } from 'react'

/**
 * UrlSubmission component
 *
 * Provides a styled URL input form. Calls `onSubmit(url)` when the user
 * submits a valid URL.
 *
 * Props:
 *   onSubmit (fn)   – called with the URL string when the user submits.
 *   loading  (bool) – disables the form while a test is in progress.
 */
export default function UrlSubmission({ onSubmit, loading = false }) {
    const [value, setValue] = useState('')
    const [validationError, setValidationError] = useState('')

    const isValidUrl = (str) => {
        try {
            const u = new URL(str)
            return u.protocol === 'http:' || u.protocol === 'https:'
        } catch {
            return false
        }
    }

    const handleSubmit = (e) => {
        e.preventDefault()
        setValidationError('')

        const trimmed = value.trim()
        if (!trimmed) {
            setValidationError('Please enter a URL.')
            return
        }
        if (!isValidUrl(trimmed)) {
            setValidationError('Please enter a valid URL (e.g. https://example.com).')
            return
        }

        onSubmit(trimmed)
    }

    return (
        <form
            onSubmit={handleSubmit}
            className="w-full"
            aria-label="Website URL submission form"
        >
            <div className="flex flex-col sm:flex-row gap-3">
                <div className="flex-1 relative">
                    <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 pointer-events-none">
                        🔗
                    </span>
                    <input
                        id="url-input"
                        type="url"
                        placeholder="https://example.com"
                        value={value}
                        onChange={(e) => setValue(e.target.value)}
                        disabled={loading}
                        className="
              w-full bg-gray-800 border border-gray-700 focus:border-indigo-500
              text-gray-100 placeholder-gray-500 rounded-xl px-4 pl-10 py-3.5
              outline-none transition-colors duration-200 disabled:opacity-50
              focus:ring-2 focus:ring-indigo-500/30
            "
                        aria-label="Target website URL"
                    />
                </div>

                <button
                    type="submit"
                    disabled={loading}
                    id="submit-btn"
                    className="
            px-6 py-3.5 bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700
            text-white font-semibold rounded-xl transition-all duration-200
            disabled:opacity-50 disabled:cursor-not-allowed
            focus:outline-none focus:ring-2 focus:ring-indigo-500/60
            flex items-center gap-2 whitespace-nowrap
          "
                >
                    {loading ? (
                        <>
                            <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                            </svg>
                            Running…
                        </>
                    ) : (
                        <>
                            <span>⚡</span> Run QA Test
                        </>
                    )}
                </button>
            </div>

            {validationError && (
                <p className="mt-2 text-red-400 text-sm" role="alert">
                    {validationError}
                </p>
            )}
        </form>
    )
}
