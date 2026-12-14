export type IncidentSeverity = 'critical' | 'high' | 'medium' | 'low';
export type IncidentStatus = 'open' | 'investigating' | 'contained' | 'resolved' | 'closed';
export type StageKind =
  | 'initial-request'
  | 'normalization'
  | 'threat-detection'
  | 'context-evaluation'
  | 'policy-decision'
  | 'authorization'
  | 'execution'
  | 'evidence';

export interface IncidentSummary {
  id: string;
  title: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  application: string;
  agent: string;
  requestId: string;
  createdAt: string;
  assignedTo: string;
  tags: string[];
  summary: string;
}

export interface StageEvidence {
  id: string;
  label: string;
  type: 'log' | 'snapshot' | 'hash' | 'attachment' | 'external';
  ref: string;
  preview?: string;
}

export interface TimelineEvent {
  id: string;
  at: string;
  stage: StageKind;
  title: string;
  detail: string;
  actor: 'system' | 'policy' | 'human' | 'agent';
  outcome?: 'success' | 'blocked' | 'failed' | 'info';
  evidence?: StageEvidence[];
}

export interface Investigation {
  summary: IncidentSummary;
  timeline: TimelineEvent[];
}
