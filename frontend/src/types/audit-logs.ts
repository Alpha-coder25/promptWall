export type AuditActor = 'user' | 'agent' | 'policy' | 'system';
export type AuditAction =
  | 'request.allowed'
  | 'request.blocked'
  | 'request.redacted'
  | 'request.escalated'
  | 'policy.published'
  | 'policy.rolled_back'
  | 'approval.approved'
  | 'approval.rejected'
  | 'tool.authorized'
  | 'tool.denied'
  | 'config.updated';

export type AuditDecision = 'Allow' | 'Block' | 'Redact' | 'Escalate' | 'Review';

export type IntegrityStatus = 'verified' | 'unverified' | 'broken';

export interface AuditLog {
  id: string;
  actor: string;
  actorType: AuditActor;
  application: string;
  action: AuditAction;
  decision: AuditDecision;
  policyVersion: string;
  timestamp: string;
  /** Hash chain: currentHash = hash(prevHash + payload) */
  prevHash: string;
  currentHash: string;
  integrity: IntegrityStatus;
  metadata: Record<string, string>;
}
