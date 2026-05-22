import React, { useState, useEffect } from 'react'
import { Eye, Brain, Zap, FileText, Check } from 'lucide-react'
import { Spinner } from './GlassCard'

const STAGES = [
  { id: 1, icon: Eye,      label: 'Observing page',   key: 'observe' },
  { id: 2, icon: Brain,    label: 'Planning tests',    key: 'plan'    },
  { id: 3, icon: Zap,      label: 'Executing tests',  key: 'execute' },
  { id: 4, icon: FileText, label: 'Generating report', key: 'report'  },
]

export default function StageIndicator({ status, currentStage, error, elapsed = 0, onClear }) {
  // Format elapsed time (e.g. "2m 34s")
  const minutes = Math.floor(elapsed / 60000);
  const seconds = Math.floor((elapsed % 60000) / 1000);
  const elapsedText = minutes > 0 ? `${minutes}m ${seconds}s` : `${seconds}s`;

  if (status === 'COMPLETED') {
    return (
      <div className="flex flex-col items-center justify-center p-6 space-y-3">
        <div className="w-12 h-12 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center mb-2">
          <Check size={24} />
        </div>
        <p className="font-semibold text-emerald-400">Analysis complete! Loading report...</p>
      </div>
    );
  }

  if (status === 'FAILED' || error) {
    const isQuota = error === 'quota';
    return (
      <div className="space-y-4">
        {isQuota ? (
          <div>
            <div className="flex items-center gap-2 text-[#F59E0B] font-semibold text-base">
              <Zap size={18} /> AI Quota Limit Reached
            </div>
            <div className="text-[13px] text-[#94A3B8] mt-2">
              The AI service has reached its daily request limit.
              This resets automatically. Please try again in a few
              minutes or tomorrow.
            </div>
            <div className="mt-3 p-3 bg-[#F59E0B]/10 border border-[#F59E0B]/20 rounded-lg text-xs text-[#FCD34D]">
              💡 Tip: Upgrade to Gemini paid tier for unlimited tests
            </div>
          </div>
        ) : (
          <div>
            <div className="flex items-center gap-2 text-[#EF4444] font-semibold text-base">
              <div className="w-5 h-5 rounded-full bg-red-500/20 flex items-center justify-center text-red-500">✕</div> 
              Test Failed
            </div>
            <div className="text-[13px] text-[#94A3B8] mt-2">
              {error && error !== 'generic' ? error : 'An unexpected error occurred. Please try again.'}
            </div>
          </div>
        )}
        <button
          onClick={onClear}
          className="px-4 py-2 bg-white/5 hover:bg-white/10 rounded-lg text-sm text-white transition-colors"
        >
          Try Again
        </button>
      </div>
    );
  }

  // RUNNING or PENDING
  const isRunning = status === 'RUNNING' || elapsed > 2000;
  
  // Real stage progression directly from backend
  const activeStage = currentStage || 1;

  return (
    <div className="space-y-6">
      {!isRunning ? (
        <div className="flex items-center justify-center gap-3 py-6">
          <div className="w-3 h-3 rounded-full bg-indigo-400 animate-pulse" />
          <span className="text-indigo-300 font-medium">Queued...</span>
        </div>
      ) : (
        <div className="py-2">
          <div className="flex items-center justify-between mb-4 text-sm">
            <span className="text-indigo-300 font-medium flex items-center gap-2">
              <Spinner className="w-4 h-4 text-indigo-400" />
              AI is analyzing your website
            </span>
            <span className="text-[13px] text-indigo-400/80 font-mono w-16 text-right">{elapsedText}</span>
          </div>
          
          <div className="relative mt-8 mb-8 px-2">
            {/* Horizontal connector line background */}
            <div className="absolute top-5 md:top-6 left-[48px] right-[48px] h-[2px] bg-white/5 rounded-full z-0" />
            
            {/* Active connecting line */}
            <div 
              className="absolute top-5 md:top-6 left-[48px] h-[2px] bg-indigo-500/60 rounded-full transition-all duration-1000 ease-out z-0 shadow-[0_0_10px_rgba(99,102,241,0.4)]" 
              style={{ width: `calc(${(activeStage - 1) / (STAGES.length - 1)} * calc(100% - 96px))` }} 
            />
            
            <div className="flex justify-between relative z-10 w-full">
              {STAGES.map((stage) => {
                const isCompleted = activeStage > stage.id;
                const isActive = activeStage === stage.id;
                const isPending = activeStage < stage.id;
                const Icon = stage.icon;

                return (
                  <div key={stage.id} className="flex flex-col items-center w-24">
                    <div className={`w-10 h-10 md:w-12 md:h-12 rounded-full flex items-center justify-center relative transition-all duration-500 mb-4
                      ${isCompleted ? 'bg-[#064e3b] text-[#34d399] border-2 border-[#10b981]' : 
                        isActive ? 'bg-[#312e81] text-[#a5b4fc] border-2 border-[#818cf8] shadow-[0_0_20px_rgba(99,102,241,0.6)] animate-pulse' : 
                        'bg-[#0f172a] border border-[#334155] text-[#475569]'}`}
                    >
                      {isCompleted ? <Check size={18} strokeWidth={3} className="animate-in zoom-in duration-300" /> : <Icon size={20} strokeWidth={isActive ? 2.5 : 2} />}
                    </div>
                    
                    <div className={`text-center flex flex-col items-center transition-all duration-500 ${isPending ? 'opacity-40 scale-95' : 'opacity-100 scale-100'}`}>
                      <span className={`text-[11px] md:text-[13px] font-semibold transition-colors duration-300 whitespace-nowrap ${
                        isActive ? 'text-indigo-200 drop-shadow-[0_0_8px_rgba(165,180,252,0.8)]' : isCompleted ? 'text-emerald-400 text-opacity-90' : 'text-[#64748B]'
                      }`}>
                        {stage.label}
                      </span>
                      {isActive && (
                        <div className="mt-1.5 animate-bounce">
                          <span className="text-[9px] text-[#a5b4fc] uppercase tracking-widest font-extrabold px-2 py-0.5 rounded border border-[#6366f1] bg-[#4f46e5]/30">
                            Active
                          </span>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
