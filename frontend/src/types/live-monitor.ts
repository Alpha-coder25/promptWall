export type ThreatCategory =
  | 'Prompt Injection'
  | 'PII Leakage'
  | 'Data Exfiltration'
  | 'Jailbreak'
  | 'Toxic Content'
  | 'None';

export type EnforcementDecision = 'Allow' | 'Block' | 'Redact' | 'Escalate' | 'Review';

export interface LiveEvent {
  id: string;                  // Request ID
  application: string;
  agent: string;
  threatCategory: ThreatCategory;
  riskScore: number;           // 0-100
  decision: EnforcementDecision;
  latencyMs: number;
  timestamp: string;           // ISO
}

/* Side drawer detail model */
export interface DetectionSignal {
  id: string;
  name: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  confidence: number;          // 0-1
  description: string;
}

export interface ContextInfo {
  userId: string;
  sessionId: string;
  model: string;
  tokens: { input: number; output: number };
  ipAddress: string;
  region: string;
  device: string;
}

export interface PolicyEvaluation {
  policyId: string;
  policyName: string;
  outcome: 'pass' | 'fail' | 'warn';
  detail: string;
}

export interface LiveEventDetail extends LiveEvent {
  rawInput: string;
  normalizedInput: string;
  detectionSignals: DetectionSignal[];
  context: ContextInfo;
  policyEvaluations: PolicyEvaluation[];
  finalReasoning: string;
  redactedFields?: string[];
}