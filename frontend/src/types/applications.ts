export type HealthStatus = 'healthy' | 'degraded' | 'down';

export interface Permission {
  tool: string;
  action: string;
  data_scope: string[];
  rate_limit: Record<string, unknown> | null;
  value_limit: Record<string, unknown> | null;
}

export interface RecentDecision {
  id: string;
  tool_name: string;
  decision: 'allow' | 'deny' | 'needs_approval' | 'error';
  reason: string;
  matched_rule_ids: string[];
  created_at: string;
}

export interface ActivityPoint {
  date: string;
  calls: number;
  denied: number;
}

export interface Application {
  id: string;
  name: string;
  owner: string;
  environment: string;
  status: string;
  health: HealthStatus;
  created_at: string;
  last_activity: string | null;
  permissions: Permission[];
  recent_decisions: RecentDecision[];
  total_calls: number;
  denied: number;
  activity: ActivityPoint[];
}

export interface ActiveRulePack {
  pack: string;
  version: number;
  rules: {
    id: string;
    description: string | null;
    action: string | null;
  }[];
}

export interface ApplicationsData {
  generated_at: string;
  has_activity: boolean;
  active_rule_pack: ActiveRulePack | null;
  applications: Application[];
}
