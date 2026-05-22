import React, { useState, useCallback, useEffect } from 'react'
import { X, CheckCircle, AlertCircle, Info } from 'lucide-react'

let _addToast = null
export const toast = (type, message) => _addToast?.(type, message)

const ICONS = {
  success: CheckCircle,
  error:   AlertCircle,
  info:    Info,
}

let nextId = 0

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const addToast = useCallback((type, message) => {
    const id = ++nextId
    setToasts(t => [...t, { id, type, message }])
    setTimeout(() => setToasts(t => t.filter(x => x.id !== id)), 4000)
  }, [])

  useEffect(() => { _addToast = addToast; return () => { _addToast = null } }, [addToast])

  const remove = id => setToasts(t => t.filter(x => x.id !== id))

  return (
    <>
      {children}
      <div className="toast-container" role="region" aria-label="Notifications">
        {toasts.map(({ id, type, message }) => {
          const Icon = ICONS[type] ?? Info
          return (
            <div key={id} className={`toast toast-${type}`} role="alert">
              <Icon size={16} className="flex-shrink-0" />
              <span className="flex-1 text-sm">{message}</span>
              <button
                onClick={() => remove(id)}
                className="flex-shrink-0 opacity-60 hover:opacity-100"
                aria-label="Dismiss"
              >
                <X size={14} />
              </button>
            </div>
          )
        })}
      </div>
    </>
  )
}

export function useToast() {
  return useCallback((type, message) => _addToast?.(type, message), [])
}
