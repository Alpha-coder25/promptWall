export interface PolicyRule {
  id: string;
  description: string | null;
  action: string | null;
  severity: string | null;
  approver_role: string | null;
  when: Record<string, unknown> | null;
  message: string | null;
}

export interface RulePack {
  id: string;
  pack: string;
  version: number;
  active: boolean;
  created_by: string;
  created_at: string | null;
  description?: string | null;
  rules?: PolicyRule[];
  rule_count?: number;
}

export interface ToolDecision {
  id: string;
  agent: string;
  tool_name: string;
  arguments: Record<string, unknown>;
  decision: 'allow' | 'deny' | 'needs_approval' | 'error';
  reason: string;
  matched_rule_ids: string[];
  created_at: string;
}

export interface PolicyEnforcementData {
  generated_at: string;
  has_activity: boolean;
  active_rule_pack: RulePack | null;
  packs: RulePack[];
  decision_counts: { decision: string; count: number }[];
  recent_decisions: ToolDecision[];
}
