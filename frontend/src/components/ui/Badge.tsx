import type { ReactNode } from 'react';

interface BadgeProps {
  children: ReactNode;
  tone?: 'cyan' | 'emerald' | 'amber' | 'red' | 'purple' | 'slate' | 'success' | 'critical' | 'high' | 'medium' | 'low';
  className?: string;
}

const tones = {
  cyan: 'border-cyan-500/30 bg-cyan-500/10 text-cyan-300',
  emerald: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  amber: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  red: 'border-red-500/30 bg-red-500/10 text-red-300',
  purple: 'border-purple-500/30 bg-purple-500/10 text-purple-300',
  slate: 'border-slate-600 bg-slate-500/10 text-slate-300',
  success: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  critical: 'border-red-500/30 bg-red-500/10 text-red-300',
  high: 'border-orange-500/30 bg-orange-500/10 text-orange-300',
  medium: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  low: 'border-slate-600 bg-slate-500/10 text-slate-300',
};

export default function Badge({ children, tone = 'slate', className = '' }: BadgeProps) {
  return <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs ${tones[tone]} ${className}`}>{children}</span>;
}
