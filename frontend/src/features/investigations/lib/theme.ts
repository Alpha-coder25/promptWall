import type { IncidentSeverity, IncidentStatus, StageKind } from '@/types/investigations';

export const severityTheme: Record<IncidentSeverity, string> = {
  critical: 'bg-red-500/15 text-red-400 border-red-500/30',
  high: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  medium: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30',
  low: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
};

export const statusTheme: Record<IncidentStatus, string> = {
  open: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30',
  investigating: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30',
  contained: 'bg-purple-500/15 text-purple-400 border-purple-500/30',
  resolved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  closed: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
};

export const stageIconColor: Record<StageKind, string> = {
  'initial-request': 'text-cyan-400',
  normalization: 'text-sky-400',
  'threat-detection': 'text-red-400',
  'context-evaluation': 'text-purple-400',
  'policy-decision': 'text-yellow-400',
  authorization: 'text-orange-400',
  execution: 'text-emerald-400',
  evidence: 'text-slate-400',
};

export const outcomeTone: Record<string, string> = {
  success: 'text-emerald-400',
  blocked: 'text-red-400',
  failed: 'text-orange-400',
  info: 'text-slate-400',
};
