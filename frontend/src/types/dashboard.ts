export interface KpiMetric {
  id: string;
  label: string;
  value: number;
  unit?: string;
  trendPct: number;        // + or -
  trendDir: 'up' | 'down' | 'flat';
  comparePeriod: string;   // "vs last 24h"
  invertTrend?: boolean;   // for "threats" lower is better
  intent: 'neutral' | 'good' | 'bad' | 'warn';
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
  color: string;
}

export interface RiskBucket {
  bucket: string; // "0-20", "21-40" ...
  count: number;
}

export interface EnforcementStat {
  decision: 'Allow' | 'Block' | 'Redact' | 'Escalate' | 'Review';
  count: number;
  color: string;
}

export interface AppHealth {
  id: string;
  name: string;
  status: 'healthy' | 'degraded' | 'down';
  uptime: number;
  latencyMs: number;
  errorRate: number;
}

export interface SecurityEvent {
  id: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  title: string;
  app: string;
  time: string;
  status: 'open' | 'investigating' | 'resolved';
}