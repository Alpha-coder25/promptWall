export type PolicyStatus = 'draft' | 'published' | 'archived';
export type PolicyAction = 'Allow' | 'Block' | 'Redact' | 'Escalate' | 'Review';

export type ConditionField =
  | 'threat_category'
  | 'risk_score'
  | 'application'
  | 'agent'
  | 'trust_level'
  | 'source'
  | 'tool_name';

export type ConditionOperator = 'equals' | 'not_equals' | 'gt' | 'lt' | 'gte' | 'lte' | 'contains' | 'in';

export interface Condition {
  id: string;
  field: ConditionField;
  operator: ConditionOperator;
  value: string | number | string[];
}

export interface PolicyAction_ {
  type: PolicyAction;
  params?: Record<string, string>;
}

export interface Policy {
  id: string;
  name: string;
  description: string;
  status: PolicyStatus;
  priority: number;            // lower = higher precedence
  enabled: boolean;
  conditions: Condition[];
  logic: 'AND' | 'OR';
  action: PolicyAction_;
  version: number;
  updatedAt: string;
  updatedBy: string;
}

export interface PolicyVersion {
  version: number;
  updatedAt: string;
  updatedBy: string;
  status: PolicyStatus;
  changes: string;
}

export interface SimulationSample {
  id: string;
  requestId: string;
  threatCategory: string;
  riskScore: number;
  application: string;
  trustLevel: string;
}

export interface SimulationResult {
  sampleId: string;
  requestId: string;
  matched: boolean;
  matchedPolicyId?: string;
  decision: PolicyAction;
  reason: string;
}