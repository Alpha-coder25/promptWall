export type TrustLevel = 'trusted' | 'standard' | 'untrusted';
export type RiskLevel = 'critical' | 'high' | 'medium' | 'low';

export interface ContextDetection {
  id: string;
  category: string;
  layer: string;
  score: number;
  signal?: string | null;
  preview?: string | null;
}

export interface ContextSegment {
  id: string;
  position: number;
  role: string;
  channel: string;
  trust: TrustLevel;
  label_source: string;
  source_id: string | null;
  flags: string[];
  content_hash: string;
  risk_contribution: number;
  verified: boolean;
  detections: ContextDetection[];
}

export interface ContextRiskFactor {
  id: string;
  factor: string;
  weight: number;
  severity: RiskLevel;
  detail: string;
  signal?: string | null;
  preview?: string | null;
}

export interface ContextToolCall {
  id: string;
  tool_name: string;
  agent: string;
  args: Record<string, unknown>;
  decision: 'allow' | 'deny' | 'needs_approval' | 'error';
  reason: string;
  matched_rule_ids: string[];
  created_at: string;
}

export interface ContextRequestInfo {
  id: string;
  decision: 'allow' | 'sanitize' | 'block';
  final_score: number;
  inspection_status: string;
  policy_version: number | null;
  latency_ms: number;
  created_at: string;
}

export interface ContextAnalysis {
  generated_at: string;
  has_activity: boolean;
  request: ContextRequestInfo | null;
  overall_trust_score: number;
  overall_risk: RiskLevel;
  segments: ContextSegment[];
  risk_factors: ContextRiskFactor[];
  tools: ContextToolCall[];
}
