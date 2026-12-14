import type { ApprovalStatus, ExecutionStatus, RiskLevel } from '@/types/approvals';

export const approvalTheme: Record<ApprovalStatus, string> = {
  pending: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
  approved: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  rejected: 'bg-red-500/10 text-red-400 border-red-500/30',
  expired: 'bg-slate-500/10 text-slate-400 border-slate-500/30',
};

export const executionTheme: Record<ExecutionStatus, string> = {
  'not-started': 'bg-slate-500/10 text-slate-400 border-slate-500/30',
  queued: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30',
  executing: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
  succeeded: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  failed: 'bg-orange-500/10 text-orange-400 border-orange-500/30',
  aborted: 'bg-red-500/10 text-red-400 border-red-500/30',
};

export const riskTheme: Record<RiskLevel, string> = {
  critical: 'bg-red-500/15 text-red-400 border-red-500/30',
  high: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  medium: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30',
  low: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
};

export const executionLabel: Record<ExecutionStatus, string> = {
  'not-started': 'Not Started',
  queued: 'Queued',
  executing: 'Executing',
  succeeded: 'Succeeded',
  failed: 'Failed',
  aborted: 'Aborted',
};
