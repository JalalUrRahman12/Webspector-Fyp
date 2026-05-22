import { createContext, useContext, useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  
  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setUser(session?.user ?? null)
      setLoading(false)
    })
    
    const { data: { subscription } } = 
      supabase.auth.onAuthStateChange((_event, session) => {
        setUser(session?.user ?? null)
      })
    
    return () => subscription.unsubscribe()
  }, [])
  
  const signUp = async (email, password) => {
    const { data, error } = await supabase.auth.signUp({
      email, password
    })
    return { data, error }
  }
  
  const signIn = async (email, password) => {
    const { data, error } = 
      await supabase.auth.signInWithPassword({ email, password })
    return { data, error }
  }
  
  const signOut = async () => {
    await supabase.auth.signOut()
  }
  
  const getToken = async () => {
    const { data: { session } } = await supabase.auth.getSession()
    return session?.access_token || null
  }
  
  return (
    <AuthContext.Provider value={{
      user, loading, signUp, signIn, signOut, getToken
    }}>
      {!loading && children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
