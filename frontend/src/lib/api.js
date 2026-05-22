import { supabase } from './supabase'

const BASE_URL = 'http://localhost:8000'

const getHeaders = async () => {
  const { data: { session } } = await supabase.auth.getSession()
  const headers = { 'Content-Type': 'application/json' }
  if (session?.access_token) {
    headers['Authorization'] = `Bearer ${session.access_token}`
  }
  return headers
}

export const api = {
  post: async (path, body) => {
    const headers = await getHeaders()
    const res = await fetch(BASE_URL + path, {
      method: 'POST',
      headers,
      body: JSON.stringify(body)
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
  },
  
  get: async (path) => {
    const headers = await getHeaders()
    const res = await fetch(BASE_URL + path, { headers })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
  }
}
