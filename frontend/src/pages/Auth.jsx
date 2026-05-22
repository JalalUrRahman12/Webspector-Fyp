import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Mail, Lock, Eye, EyeOff, AlertCircle, Sparkles, Code, Smartphone } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Auth() {
  const [isLogin, setIsLogin] = useState(true)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)
  
  const { signIn, signUp, user } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    if (user) navigate('/dashboard')
  }, [user, navigate])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setSuccess(null)

    if (!isLogin && password !== confirmPassword) {
      setError('Passwords do not match')
      return
    }

    setLoading(true)
    
    if (isLogin) {
      const { error } = await signIn(email, password)
      if (error) setError(error.message)
      else navigate('/dashboard')
    } else {
      const { error } = await signUp(email, password)
      if (error) setError(error.message)
      else setSuccess('✓ Check your email to confirm your account')
    }
    
    setLoading(false)
  }

  // Animation variants
  const slideInLeft = {
    hidden: { opacity: 0, x: -30 },
    visible: { opacity: 1, x: 0, transition: { duration: 0.6, ease: 'easeOut' } }
  }
  const slideInRight = {
    hidden: { opacity: 0, x: 30 },
    visible: { opacity: 1, x: 0, transition: { duration: 0.6, ease: 'easeOut', delay: 0.1 } }
  }
  const staggerContainer = {
    hidden: { opacity: 0 },
    visible: { opacity: 1, transition: { staggerChildren: 0.1, delayChildren: 0.3 } }
  }
  const cardVariant = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: 'easeOut' } }
  }

  return (
    <div className="flex w-full min-h-screen bg-[#0A0A0A] text-[#F8FAFC]">
      
      {/* Left Panel - Branding (Hidden on Mobile) */}
      <motion.div 
        initial="hidden" 
        animate="visible" 
        variants={slideInLeft}
        className="hidden md:flex flex-col justify-center items-start w-[60%] p-16 lg:p-24 relative overflow-hidden"
        style={{
          background: 'linear-gradient(135deg, #000000 0%, #0D0D1A 50%, #0A0A0F 100%)'
        }}
      >
        {/* Animated Orbs */}
        <div 
          className="absolute top-[-10%] left-[-10%] w-[500px] h-[500px] rounded-full bg-indigo-500 blur-[120px] pointer-events-none"
          style={{ opacity: 0.15, animation: 'pulse 4s ease-in-out infinite alternate' }}
        />
        <div 
          className="absolute bottom-[-10%] right-[-10%] w-[600px] h-[600px] rounded-full bg-purple-600 blur-[150px] pointer-events-none"
          style={{ opacity: 0.1, animation: 'pulse 5s ease-in-out infinite alternate-reverse' }}
        />

        <div className="z-10 max-w-lg">
          <div className="flex items-center gap-4 mb-4">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#6366F1] to-[#8B5CF6] flex items-center justify-center shadow-[0_0_20px_rgba(99,102,241,0.3)]">
              <Sparkles size={24} color="white" />
            </div>
            <h1 className="text-4xl font-bold tracking-tight text-white">WebSpector</h1>
          </div>
          <p className="text-xl text-[var(--text-secondary)] mb-12">AI-Powered Website QA</p>

          <motion.div 
            variants={staggerContainer}
            initial="hidden"
            animate="visible"
            className="flex flex-col gap-3"
          >
            {[
              { icon: Sparkles, title: "Deep Analysis", desc: "Scans 19+ bug types across every page element" },
              { icon: Code, title: "Zero Scripts", desc: "AI generates tests dynamically — no setup needed" },
              { icon: Smartphone, title: "3 Viewports", desc: "Desktop, tablet, mobile — tested simultaneously" }
            ].map((feature, i) => (
              <motion.div 
                key={i}
                variants={cardVariant}
                className="flex items-start gap-4 p-4 rounded-xl backdrop-blur-md"
                style={{
                  background: 'rgba(99,102,241,0.08)',
                  border: '1px solid rgba(99,102,241,0.2)',
                }}
              >
                <div className="mt-1 p-2 bg-indigo-500/20 rounded-lg text-indigo-400">
                  <feature.icon size={18} />
                </div>
                <div>
                  <h3 className="font-semibold text-white text-[15px]">{feature.title}</h3>
                  <p className="text-sm text-[var(--text-muted)] mt-1">{feature.desc}</p>
                </div>
              </motion.div>
            ))}
          </motion.div>

          <p className="absolute bottom-12 left-16 lg:left-24 text-sm text-[var(--text-muted)] opacity-60">
            "Trusted by developers who ship quality code"
          </p>
        </div>
      </motion.div>

      {/* Right Panel - Auth Form */}
      <motion.div 
        initial="hidden" 
        animate="visible" 
        variants={slideInRight}
        className="w-full md:w-[40%] flex flex-col justify-center px-8 sm:px-16"
        style={{ borderLeft: '1px solid rgba(255,255,255,0.06)' }}
      >
        <div className="w-full max-w-[360px] mx-auto">
          
          {/* Mobile Logo */}
          <div className="md:hidden flex items-center gap-3 mb-10">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#6366F1] to-[#8B5CF6] flex items-center justify-center">
              <Sparkles size={16} color="white" />
            </div>
            <h1 className="text-xl font-bold text-white">WebSpector</h1>
          </div>

          {/* Tab Switcher */}
          <div className="flex bg-white/[0.04] p-1 rounded-xl mb-10 border border-white/[0.05]">
            <button 
              onClick={() => { setIsLogin(true); setError(null); setSuccess(null); }}
              className={`flex-1 py-2 text-sm font-medium rounded-lg transition-all duration-200 ${
                isLogin ? 'bg-[#6366F1] text-white shadow-md' : 'text-[var(--text-muted)] hover:text-white'
              }`}
            >
              Sign In
            </button>
            <button 
              onClick={() => { setIsLogin(false); setError(null); setSuccess(null); }}
              className={`flex-1 py-2 text-sm font-medium rounded-lg transition-all duration-200 ${
                !isLogin ? 'bg-[#6366F1] text-white shadow-md' : 'text-[var(--text-muted)] hover:text-white'
              }`}
            >
              Create Account
            </button>
          </div>

          {/* Headers */}
          <div className="mb-8">
            <h2 className="text-2xl font-bold text-white mb-2">
              {isLogin ? 'Welcome back' : 'Create your account'}
            </h2>
            <p className="text-[var(--text-muted)] text-[15px]">
              {isLogin ? 'Sign in to your WebSpector account' : 'Start finding bugs in minutes'}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            
            <div>
              <label className="block text-sm font-medium text-[var(--text-secondary)] mb-1.5 ml-1">Email address</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
                  <Mail size={16} className="text-[#64748B]" />
                </div>
                <input
                  type="email"
                  required
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full h-12 bg-white/[0.04] border border-white/[0.08] rounded-xl pl-10 pr-4 text-sm text-[#F8FAFC] placeholder-[#475569] transition-all focus:border-[#6366F1] focus:ring-[3px] focus:ring-indigo-500/15 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-[var(--text-secondary)] mb-1.5 ml-1">Password</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
                  <Lock size={16} className="text-[#64748B]" />
                </div>
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  placeholder="Your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full h-12 bg-white/[0.04] border border-white/[0.08] rounded-xl pl-10 pr-10 text-sm text-[#F8FAFC] placeholder-[#475569] transition-all focus:border-[#6366F1] focus:ring-[3px] focus:ring-indigo-500/15 focus:outline-none"
                />
                <button 
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 pr-3.5 flex items-center text-[#64748B] hover:text-white transition-colors"
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {!isLogin && (
              <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }}>
                <label className="block text-sm font-medium text-[var(--text-secondary)] mb-1.5 ml-1 mt-1">Confirm Password</label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
                    <Lock size={16} className="text-[#64748B]" />
                  </div>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    placeholder="Confirm password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full h-12 bg-white/[0.04] border border-white/[0.08] rounded-xl pl-10 pr-4 text-sm text-[#F8FAFC] placeholder-[#475569] transition-all focus:border-[#6366F1] focus:ring-[3px] focus:ring-indigo-500/15 focus:outline-none"
                  />
                </div>
              </motion.div>
            )}

            <button 
              type="submit" 
              disabled={loading}
              className="w-full h-12 mt-2 rounded-xl font-semibold text-white shadow-lg shadow-indigo-500/20 active:scale-[0.98] transition-all group disabled:opacity-70 disabled:active:scale-100 flex justify-center items-center gap-2"
              style={{ background: 'linear-gradient(135deg, #6366F1, #8B5CF6)' }}
            >
              {loading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                  <span>{isLogin ? 'Signing in...' : 'Creating...'}</span>
                </>
              ) : (
                <>
                  {isLogin ? 'Sign In' : 'Create Account'}
                  <span className="group-hover:translate-x-1 transition-transform">→</span>
                </>
              )}
            </button>
            
            {!isLogin && (
              <p className="text-center text-[12px] text-[#475569] mt-2 tracking-wide font-medium">
                ✓ Free forever<span className="mx-2">•</span>✓ No credit card<span className="mx-2">•</span>✓ Instant access
              </p>
            )}
          </form>

          {/* Feedback Messages */}
          {error && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mt-6 flex items-start gap-2.5 p-3 rounded-lg bg-red-500/10 border border-red-500/30">
              <AlertCircle size={16} className="text-red-400 mt-0.5 shrink-0" />
              <p className="text-[13px] text-red-300 leading-snug">{error}</p>
            </motion.div>
          )}

          {success && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mt-6 flex items-start gap-2.5 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
              <Sparkles size={16} className="text-emerald-400 mt-0.5 shrink-0" />
              <p className="text-[13px] text-emerald-300 leading-snug">{success}</p>
            </motion.div>
          )}

        </div>
      </motion.div>
    </div>
  )
}
