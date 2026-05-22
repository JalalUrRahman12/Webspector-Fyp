import React, { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import ParticleNetwork from '../components/three/ParticleNetwork'
import {
  ArrowRight, Play, Eye, Brain, Zap, Shield,
  Search, ChevronDown, Star, Check, AlertCircle, AlertTriangle, Bug
} from 'lucide-react'

gsap.registerPlugin(ScrollTrigger)

// ─── Constants ──────────────────────────────────────────────────────────────

const TYPEWRITER_LINES = [
  'Finds broken links',
  'Detects accessibility issues',
  'Tests mobile layouts',
  'Catches JavaScript errors',
  'Validates form behaviour',
  'Checks responsiveness',
]

const STATS = [
  { num: 19, label: 'Bug Types Detected', suffix: '+' },
  { num: 3,  label: 'Viewports Tested',   suffix: 'x' },
  { num: 5,  label: 'Pages Deep Crawl',   suffix: ''  },
  { num: 0,  label: 'Scripts Needed',     suffix: ''  },
]

const FEATURES = [
  {
    icon: Eye,
    title: 'Observe',
    tag: 'Stage 1',
    desc: 'Full screenshot capture, DOM tree inspection, and visual state analysis across every page state.',
    gradient: 'linear-gradient(135deg, #6366F1, #4F46E5)',
    glow: 'rgba(99,102,241,0.25)',
  },
  {
    icon: Brain,
    title: 'Plan',
    tag: 'Stage 2',
    desc: 'AI synthesises your exact page structure and generates a custom, targeted test suite — no scripts needed.',
    gradient: 'linear-gradient(135deg, #8B5CF6, #7C3AED)',
    glow: 'rgba(139,92,246,0.25)',
  },
  {
    icon: Zap,
    title: 'Detect',
    tag: 'Stage 3',
    desc: 'Autonomous execution finds real bugs with evidence and reproduction steps. Zero false positives.',
    gradient: 'linear-gradient(135deg, #F59E0B, #D97706)',
    glow: 'rgba(245,158,11,0.25)',
  },
]

const MOCK_BUGS = [
  {
    id: 'b1', severity: 'critical', color: '#EF4444', badge: 'badge-critical',
    title: 'Form submits without required field validation',
    desc: 'The contact form allows submission when required email field is empty.',
    fix: 'Add HTML5 required attribute and server-side validation.',
    icon: AlertCircle,
  },
  {
    id: 'b2', severity: 'major', color: '#F59E0B', badge: 'badge-major',
    title: 'Navigation menu inaccessible on mobile viewport',
    desc: 'The hamburger menu button has no aria-label; menu items are not keyboard-focusable.',
    fix: 'Add aria-label="Open menu" and ensure tab-order works on mobile.',
    icon: AlertTriangle,
  },
  {
    id: 'b3', severity: 'minor', color: '#EAB308', badge: 'badge-minor',
    title: 'Hero image missing alt text (WCAG 1.1.1)',
    desc: 'Hero image lacks descriptive alt text, failing accessibility audit.',
    fix: 'Add descriptive alt="..." to the hero <img> element.',
    icon: Bug,
  },
]

// ─── Typewriter hook ─────────────────────────────────────────────────────────

function useTypewriter(lines, speed = 75, pauseMs = 1800) {
  const [display, setDisplay] = useState('')
  const [lineIdx, setLineIdx] = useState(0)
  const [charIdx, setCharIdx] = useState(0)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    const current = lines[lineIdx]
    let timeout

    if (!deleting && charIdx < current.length) {
      timeout = setTimeout(() => setCharIdx(c => c + 1), speed)
    } else if (!deleting && charIdx === current.length) {
      timeout = setTimeout(() => setDeleting(true), pauseMs)
    } else if (deleting && charIdx > 0) {
      timeout = setTimeout(() => setCharIdx(c => c - 1), speed / 2)
    } else if (deleting && charIdx === 0) {
      setDeleting(false)
      setLineIdx(i => (i + 1) % lines.length)
    }

    setDisplay(current.slice(0, charIdx))
    return () => clearTimeout(timeout)
  }, [charIdx, deleting, lineIdx, lines, speed, pauseMs])

  return display
}

// ─── Animated stat — resets on exit, replays on every entry ─────────────────

function AnimatedStat({ num, suffix, label }) {
  const numRef = useRef(null)
  const rafRef = useRef(null)

  useEffect(() => {
    const el = numRef.current
    if (!el) return

    const runAnim = () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current)
      const start = performance.now()
      const duration = 1600
      const step = (now) => {
        const t = Math.min((now - start) / duration, 1)
        const ease = 1 - Math.pow(1 - t, 3)
        el.textContent = Math.round(num * ease)
        if (t < 1) rafRef.current = requestAnimationFrame(step)
        else el.textContent = num
      }
      rafRef.current = requestAnimationFrame(step)
    }

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          runAnim()
        } else {
          // Reset to 0 so next entry starts fresh
          if (rafRef.current) cancelAnimationFrame(rafRef.current)
          el.textContent = 0
        }
      },
      { threshold: 0.3 }
    )
    observer.observe(el)
    return () => { observer.disconnect(); if (rafRef.current) cancelAnimationFrame(rafRef.current) }
  }, [num])

  return (
    <div className="stat-card py-10 border-r border-b border-[var(--border-color)] last:border-r-0 md:[&:nth-child(n+3)]:border-b-0 flex flex-col items-center justify-center gap-1">
      <p className="text-5xl font-extrabold font-[var(--font-heading)] tabular-nums" style={{ color: '#818CF8' }}>
        <span ref={numRef}>0</span>
        {suffix && <span>{suffix}</span>}
      </p>
      <p className="text-xs font-semibold uppercase tracking-widest text-[var(--text-muted)]">
        {label}
      </p>
    </div>
  )
}

import { useAuth } from '../context/AuthContext'

export default function Landing() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const heroRef  = useRef(null)
  const featsRef = useRef(null)
  const typed    = useTypewriter(TYPEWRITER_LINES)

  const scrollToSample = () => {
    document.getElementById('sample-output')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  // Hero entrance stagger
  useEffect(() => {
    const el = heroRef.current
    if (!el) return
    const items = el.querySelectorAll('[data-hero]')
    gsap.fromTo(items,
      { opacity: 0, y: 40 },
      { opacity: 1, y: 0, duration: 0.7, stagger: 0.12, ease: 'power3.out', delay: 0.3 }
    )
  }, [])

  // Feature cards entrance
  useEffect(() => {
    const el = featsRef.current
    if (!el) return
    const cards = el.querySelectorAll('[data-feat-card]')
    gsap.fromTo(cards,
      { opacity: 0, y: 50 },
      {
        opacity: 1, y: 0,
        duration: 0.6, stagger: 0.15, ease: 'power3.out',
        scrollTrigger: { trigger: el, start: 'top 82%' },
      }
    )
  }, [])

  return (
    <div className="min-h-screen" style={{ background: 'var(--bg-primary)' }}>

      {/* ── Hero ───────────────────────────────────────────────────────── */}
      <section
        ref={heroRef}
        className="relative min-h-screen flex flex-col items-center justify-center text-center px-6 overflow-hidden"
      >
        {/* 3D particle background */}
        <ParticleNetwork />

        {/* Glow overlay */}
        <div className="absolute inset-0 pointer-events-none" style={{
          background: [
            'radial-gradient(ellipse 80% 60% at 50% 30%, rgba(99,102,241,0.15) 0%, transparent 65%)',
            'radial-gradient(ellipse 40% 30% at 30% 70%, rgba(139,92,246,0.06) 0%, transparent 60%)',
          ].join(', '),
        }} />

        {/* Nav */}
        <div className="absolute top-0 left-0 right-0 flex items-center justify-between px-8 py-5 z-20">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-xl animated-gradient flex items-center justify-center">
              <Zap size={15} className="text-white" />
            </div>
            <span className="font-bold text-sm text-[var(--text-primary)] tracking-wide" style={{ fontFamily: 'var(--font-heading)' }}>
              WebSpector
            </span>
          </div>
          {user ? (
            <button className="btn-ghost text-sm px-5 py-2" onClick={() => navigate('/dashboard')}>
              Launch App →
            </button>
          ) : (
            <button className="btn-ghost text-sm px-5 py-2" onClick={() => navigate('/login')}>
              Sign In →
            </button>
          )}
        </div>



        {/* Headline */}
        <h1
          data-hero
          className="text-5xl sm:text-6xl md:text-[5.5rem] font-extrabold leading-[1.08] mb-5 z-10"
          style={{ fontFamily: 'var(--font-heading)' }}
        >
          <span className="gradient-text">AI-Powered</span>
          <br />
          <span className="text-[var(--text-primary)]">Website QA</span>
        </h1>

        {/* Subtitle */}
        <p data-hero className="text-lg md:text-xl text-[var(--text-secondary)] mb-3 max-w-lg z-10">
          Autonomous bug detection. Zero scripts.
        </p>

        {/* Typewriter */}
        <div data-hero className="h-9 mb-10 flex items-center justify-center z-10">
          <span className="text-base md:text-lg font-semibold typewriter-cursor" style={{ color: '#818CF8' }}>
            {typed}
          </span>
        </div>

        {/* CTAs */}
        <div data-hero className="flex flex-col sm:flex-row gap-4 mb-12 z-10">
          <button
            id="cta-start"
            className="btn-primary flex items-center gap-2 text-base px-9 py-4"
            onClick={() => navigate(user ? '/test' : '/login')}
          >
            Start Testing <ArrowRight size={18} />
          </button>
          <button
            id="cta-demo"
            className="btn-ghost flex items-center gap-2 text-base px-9 py-4"
            onClick={scrollToSample}
          >
            <Play size={16} /> View Demo Report
          </button>
        </div>

        <div data-hero className="text-center z-10">
          <p className="text-[13px] text-[#475569]">Trusted by developers who ship quality code.</p>
        </div>

        {/* Scroll cue */}
        <div data-hero className="absolute bottom-8 left-1/2 -translate-x-1/2 animate-float z-10">
          <ChevronDown size={20} className="text-[var(--text-muted)] opacity-50" />
        </div>
      </section>

      {/* ── Stats bar ──────────────────────────────────────────────────── */}
      <section className="py-20 px-6 relative">
        {/* Glow */}
        <div className="absolute inset-0 pointer-events-none" style={{
          background: 'radial-gradient(ellipse 60% 40% at 50% 50%, rgba(99,102,241,0.06) 0%, transparent 70%)'}} />
        <div className="max-w-5xl mx-auto relative">
          <p className="text-center text-xs font-semibold uppercase tracking-widest text-indigo-400 mb-8">
            By the numbers
          </p>
          <div
            className="glass grid grid-cols-2 md:grid-cols-4 overflow-hidden"
            style={{
              borderRadius: 20,
              borderColor: 'rgba(99,102,241,0.18)',
              boxShadow: '0 0 60px rgba(99,102,241,0.06), inset 0 1px 0 rgba(255,255,255,0.04)'
            }}
          >
            {STATS.map(({ num, label, suffix }, i) => (
              <AnimatedStat key={i} num={num} label={label} suffix={suffix} />
            ))}
          </div>
        </div>
      </section>

      {/* ── Feature cards ──────────────────────────────────────────────── */}
      <section ref={featsRef} className="py-10 px-6 pb-20 relative">
        {/* Ambient glow */}
        <div className="absolute inset-0 pointer-events-none" style={{
          background: 'radial-gradient(ellipse 80% 50% at 50% 80%, rgba(99,102,241,0.08) 0%, transparent 65%)'}} />
        <div className="max-w-5xl mx-auto relative">
          <div className="text-center mb-14">
            <p className="text-xs font-semibold uppercase tracking-widest text-indigo-400 mb-3">
              How it works
            </p>
            <h2
              className="text-3xl md:text-4xl font-extrabold text-[var(--text-primary)] mb-4"
              style={{ fontFamily: 'var(--font-heading)' }}
            >
              Three agentic stages.
              <br />
              <span className="gradient-text">One complete QA report.</span>
            </h2>
            <p className="text-[var(--text-muted)] max-w-md mx-auto">
              WebSpector runs fully autonomously — observe, plan, detect — without any configuration from you.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {FEATURES.map(({ icon: Icon, title, tag, desc, gradient, glow }, i) => (
              <div
                key={i}
                data-feat-card
                className="glass glass-hover flex flex-col gap-5 p-7 group"
                style={{ willChange: 'transform' }}
              >
                <div className="relative">
                  <div
                    className="w-14 h-14 rounded-2xl flex items-center justify-center"
                    style={{ background: gradient, boxShadow: `0 8px 24px ${glow}` }}
                  >
                    <Icon size={24} className="text-white" />
                  </div>
                  <span className="absolute -top-2 -right-2 text-[10px] font-bold px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                    {tag}
                  </span>
                </div>

                <div>
                  <h3
                    className="text-xl font-bold text-[var(--text-primary)] mb-2"
                    style={{ fontFamily: 'var(--font-heading)' }}
                  >
                    {title}
                  </h3>
                  <p className="text-sm text-[var(--text-secondary)] leading-relaxed">{desc}</p>
                </div>

                <div className="mt-auto">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider"
                    style={{ background: 'rgba(99,102,241,0.12)', border: '1px solid rgba(99,102,241,0.25)', color: '#818CF8' }}>
                    {tag} of 4
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Sample Report Preview ───────────────────────────────────────── */}
      <section id="sample-output" className="py-16 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-12">
            <p className="text-xs font-semibold uppercase tracking-widest text-indigo-400 mb-3">
              Sample Output
            </p>
            <h2
              className="text-3xl font-extrabold text-[var(--text-primary)] mb-4"
              style={{ fontFamily: 'var(--font-heading)' }}
            >
              Real bugs. Real evidence.
            </h2>
            <p className="text-[var(--text-muted)] max-w-md mx-auto">
              Every bug includes description, evidence, reproduction steps, and a suggested fix.
            </p>
          </div>

          <div className="glass p-6 md:p-8" style={{ borderColor: 'rgba(99,102,241,0.2)' }}>
            {/* Summary cards */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
              {[
                { label: 'Bugs Found', value: '11', color: '#818CF8' },
                { label: 'Critical',   value: '3',  color: '#FCA5A5' },
                { label: 'Tests Run',  value: '19', color: '#FCD34D' },
                { label: 'Pages',      value: '5',  color: '#6EE7B7' },
              ].map(({ label, value, color }) => (
                <div key={label} className="rounded-xl p-4 text-center" style={{
                  background: 'rgba(255,255,255,0.02)',
                  border: '1px solid rgba(255,255,255,0.06)',
                }}>
                  <p className="text-3xl font-bold mb-0.5" style={{ color, fontFamily: 'var(--font-heading)' }}>{value}</p>
                  <p className="text-[11px] uppercase tracking-widest text-[var(--text-muted)]">{label}</p>
                </div>
              ))}
            </div>

            {/* Mock bug cards */}
            <div className="space-y-3">
              {MOCK_BUGS.map(({ id, severity, color, badge, title, desc, fix, icon: BugIcon }) => (
                <div key={id} className="rounded-xl p-4 flex items-start gap-3" style={{
                  background: `${color}06`,
                  border: `1px solid ${color}20`,
                  borderLeft: `4px solid ${color}`,
                }}>
                  <BugIcon size={16} className="flex-shrink-0 mt-0.5" style={{ color }} />
                  <div className="flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2 mb-1.5">
                      <span className="font-mono text-[11px] px-2 py-0.5 rounded" style={{ background: 'rgba(255,255,255,0.06)', color: 'var(--text-muted)' }}>
                        #{id}
                      </span>
                      <span className={`${badge} text-[11px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wide`}>
                        {severity}
                      </span>
                    </div>
                    <p className="text-sm font-semibold text-[var(--text-primary)] mb-1">{title}</p>
                    <p className="text-xs text-[var(--text-muted)] mb-2">{desc}</p>
                    <div className="p-2 rounded-lg text-xs flex items-start gap-2"
                      style={{ background: 'rgba(16,185,129,0.07)', border: '1px solid rgba(16,185,129,0.2)', color: '#6EE7B7' }}
                    >
                      <Check size={11} className="flex-shrink-0 mt-0.5" />
                      {fix}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ── CTA Banner ──────────────────────────────────────────────────── */}
      <section className="py-20 px-6">
        <div className="max-w-3xl mx-auto">
          <div
            className="glass text-center px-8 py-14"
            style={{
              background: 'linear-gradient(135deg, rgba(99,102,241,0.1), rgba(139,92,246,0.05))',
              borderColor: 'rgba(99,102,241,0.25)',
              borderRadius: 24,
              boxShadow: '0 0 80px rgba(99,102,241,0.08)',
            }}
          >
            <div className="w-16 h-16 mx-auto mb-6 rounded-2xl animated-gradient flex items-center justify-center">
              <Zap size={28} className="text-white" />
            </div>
            <h2
              className="text-3xl md:text-4xl font-extrabold text-[var(--text-primary)] mb-4"
              style={{ fontFamily: 'var(--font-heading)' }}
            >
              Ready to find your bugs?
            </h2>
            <p className="text-[var(--text-secondary)] mb-8 max-w-sm mx-auto">
              Enter any public URL and WebSpector autonomously finds real issues in minutes.
            </p>
            <button
              className="btn-primary text-base px-10 py-4 mx-auto flex items-center gap-2"
              onClick={() => navigate(user ? '/test' : '/login')}
            >
              Start Free Test <ArrowRight size={18} />
            </button>
          </div>
        </div>
      </section>

      {/* ── Footer ──────────────────────────────────────────────────────── */}
      <footer className="py-8 px-6 border-t border-[var(--border-color)]">
        <div className="max-w-5xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-lg animated-gradient flex items-center justify-center">
              <Zap size={11} className="text-white" />
            </div>
            <span className="text-sm font-bold text-[var(--text-secondary)]" style={{ fontFamily: 'var(--font-heading)' }}>
              WebSpector
            </span>
          </div>
          <p className="text-xs text-[var(--text-muted)]">
            AI-Powered Agentic Website QA · University Open House 2026
          </p>
          <div className="flex items-center gap-4 text-xs text-[var(--text-muted)]">
            <button className="hover:text-[var(--text-secondary)] transition-colors" onClick={() => navigate('/dashboard')}>
              Dashboard
            </button>
            <button className="hover:text-[var(--text-secondary)] transition-colors" onClick={() => navigate('/history')}>
              History
            </button>
          </div>
        </div>
      </footer>
    </div>
  )
}
