import type { AuditDecision, AuditAction, IntegrityStatus, AuditActor } from '@/types/audit-logs';

export const decisionTone: Record<AuditDecision, string> = {
  Allow: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30',
  Block: 'text-red-400 bg-red-500/10 border-red-500/30',
  Redact: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/30',
  Escalate: 'text-purple-400 bg-purple-500/10 border-purple-500/30',
  Review: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/30',
};

export const actionTone: Record<AuditAction, string> = {
  'request.allowed': 'text-emerald-400',
  'request.blocked': 'text-red-400',
  'request.redacted': 'text-yellow-400',
  'request.escalated': 'text-purple-400',
  'policy.published': 'text-cyan-400',
  'policy.rolled_back': 'text-orange-400',
  'approval.approved': 'text-emerald-400',
  'approval.rejected': 'text-red-400',
  'tool.authorized': 'text-emerald-400',
  'tool.denied': 'text-red-400',
  'config.updated': 'text-slate-300',
};

export const integrityTone: Record<IntegrityStatus, string> = {
  verified: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30',
  unverified: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/30',
  broken: 'text-red-400 bg-red-500/10 border-red-500/30',
};

export const actorTone: Record<AuditActor, string> = {
  user: 'text-cyan-300',
  agent: 'text-sky-300',
  policy: 'text-purple-300',
  system: 'text-slate-400',
};
