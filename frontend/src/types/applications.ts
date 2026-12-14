export type Environment = 'production' | 'staging' | 'development';
export type HealthStatus = 'healthy' | 'degraded' | 'down';

export interface Agent {
  id: string;
  name: string;
  role: string;
  identityIssuer: string;        // e.g. "spiffe://custos.local/agents/..."
  identityHash: string;          // fingerprint
  createdAt: string;
}

export interface SecurityProfile {
  id: string;
  name: string;
  description: string;
  riskTier: 'critical' | 'high' | 'medium' | 'low';
  controls: string[];            // e.g. "prompt-injection-shield", "pii-redaction"
}

export interface AssignedPolicy {
  id: string;
  name: string;
  version: string;
  status: 'published' | 'draft';
}

export interface RequestActivityPoint {
  date: string;                  // YYYY-MM-DD
  requests: number;
  blocked: number;
}

export interface Application {
  id: string;
  name: string;
  description: string;
  environment: Environment;
  apiEndpoint: string;
  health: HealthStatus;
  uptimePct: number;
  latencyMs: number;
  errorRatePct: number;
  securityProfile: SecurityProfile;
  agents: Agent[];
  assignedPolicies: AssignedPolicy[];
  activity: RequestActivityPoint[];
  createdAt: string;
  lastSeenAt: string;
}
