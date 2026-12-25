export interface KpiMetric {
  id: string;
  label: string;
  value: number;
  unit?: string;
  trendPct?: number;        // + or -
  trendDir?: 'up' | 'down' | 'flat';
  comparePeriod?: string;   // "vs last 24h"
  invertTrend?: boolean;   // for "threats" lower is better
  intent: 'neutral' | 'good' | 'bad' | 'warn';
}

export interface DashboardCounts {
  requests: number;
  allowed: number;
  sanitized: number;
  blocked: number;
  detections: number;
  threat_requests: number;
  tool_calls: number;
  tool_allowed: number;
  tool_denied: number;
  tool_needs_approval: number;
  approvals_total: number;
  approvals_pending: number;
  alerts_total: number;
  alerts_open: number;
  agents: number;
  tools: number;
}

export interface TimelinePoint {
  time: string;
  requests: number;
  threats: number;
  blocked: number;
}

export interface CategorySlice {
  name: string;
  value: number;
}

export interface RiskBucket {
  bucket: string; // "0-20", "21-40" ...
  count: number;
}

export interface EnforcementStat {
  decision: 'Allow' | 'Sanitize' | 'Block';
  count: number;
}

export interface AgentActivityRow {
  id: string;
  name: string;
  owner: string;
  environment: string;
  status: string;
  toolCalls: number;
  denied: number;
  lastActivity: string | null;
}

export interface SecurityEvent {
  id: string;
  kind: 'request' | 'tool' | 'approval' | 'alert';
  severity: 'critical' | 'high' | 'medium' | 'low';
  title: string;
  detail: string;
  time: string | null;
  status: 'open' | 'resolved';
}

export interface DashboardData {
  generated_at: string;
  has_activity: boolean;
  counts: DashboardCounts;
  timeline: TimelinePoint[];
  categories: CategorySlice[];
  risk_buckets: RiskBucket[];
  enforcement: EnforcementStat[];
  agents: AgentActivityRow[];
  recent_events: SecurityEvent[];
}
