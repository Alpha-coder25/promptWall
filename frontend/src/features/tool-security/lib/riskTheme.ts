import type { ActionRiskLevel, AuthorizationStatus, ExecutionOutcome } from '@/types/tool-security';

export const riskTheme: Record<ActionRiskLevel, { text: string; border: string; bg: string }> = {
  critical: { text: 'text-red-400', border: 'border-red-500/40', bg: 'bg-red-500/10' },
  high: { text: 'text-orange-400', border: 'border-orange-500/40', bg: 'bg-orange-500/10' },
  medium: { text: 'text-yellow-400', border: 'border-yellow-500/40', bg: 'bg-yellow-500/10' },
  low: { text: 'text-emerald-400', border: 'border-emerald-500/40', bg: 'bg-emerald-500/10' },
};

export const authTheme: Record<AuthorizationStatus, { text: string; bg: string }> = {
  authorized: { text: 'text-emerald-400', bg: 'bg-emerald-500/10' },
  pending: { text: 'text-yellow-400', bg: 'bg-yellow-500/10' },
  denied: { text: 'text-red-400', bg: 'bg-red-500/10' },
  expired: { text: 'text-slate-400', bg: 'bg-slate-500/10' },
};

export const outcomeTheme: Record<ExecutionOutcome, string> = {
  success: 'text-emerald-400',
  denied: 'text-red-400',
  error: 'text-yellow-400',
  blocked: 'text-purple-400',
};
