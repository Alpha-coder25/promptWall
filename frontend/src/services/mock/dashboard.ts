import type {
  KpiMetric, TimelinePoint, CategorySlice, RiskBucket,
  EnforcementStat, AppHealth, SecurityEvent,
} from '@/types/dashboard';

export const kpis: KpiMetric[] = [
  { id: 'requests', label: 'Total AI Requests', value: 1284302, trendPct: 12.4, trendDir: 'up', comparePeriod: 'vs last 24h', intent: 'neutral' },
  { id: 'threats', label: 'Threats Detected', value: 3421, trendPct: -8.1, trendDir: 'down', comparePeriod: 'vs last 24h', invertTrend: true, intent: 'good' },
  { id: 'blocked', label: 'Requests Blocked', value: 1187, trendPct: 4.2, trendDir: 'up', comparePeriod: 'vs last 24h', invertTrend: true, intent: 'warn' },
  { id: 'approvals', label: 'Pending Approvals', value: 27, trendPct: 3.0, trendDir: 'up', comparePeriod: 'vs last 24h', invertTrend: true, intent: 'warn' },
];

export const timeline: TimelinePoint[] = Array.from({ length: 24 }, (_, i) => {
  const h = `${String(i).padStart(2, '0')}:00`;
  const base = 40000 + Math.sin(i / 3) * 12000;
  return {
    time: h,
    requests: Math.round(base + Math.random() * 8000),
    threats: Math.round(80 + Math.random() * 120),
    blocked: Math.round(30 + Math.random() * 50),
  };
});

export const categories: CategorySlice[] = [
  { name: 'Prompt Injection', value: 1240, color: '#ef4444' },
  { name: 'PII Leakage', value: 890, color: '#f59e0b' },
  { name: 'Data Exfiltration', value: 610, color: '#8b5cf6' },
  { name: 'Jailbreak', value: 430, color: '#06b6d4' },
  { name: 'Toxic Content', value: 251, color: '#22c55e' },
];

export const riskBuckets: RiskBucket[] = [
  { bucket: '0-20', count: 82000 },
  { bucket: '21-40', count: 31000 },
  { bucket: '41-60', count: 9400 },
  { bucket: '61-80', count: 3400 },
  { bucket: '81-100', count: 1200 },
];

export const enforcement: EnforcementStat[] = [
  { decision: 'Allow', count: 1238000, color: '#22c55e' },
  { decision: 'Block', count: 1187, color: '#ef4444' },
  { decision: 'Redact', count: 4300, color: '#f59e0b' },
  { decision: 'Escalate', count: 890, color: '#8b5cf6' },
  { decision: 'Review', count: 2200, color: '#06b6d4' },
];

export const apps: AppHealth[] = [
  { id: 'a1', name: 'Support Copilot', status: 'healthy', uptime: 99.98, latencyMs: 210, errorRate: 0.2 },
  { id: 'a2', name: 'Sales Assistant', status: 'healthy', uptime: 99.91, latencyMs: 260, errorRate: 0.4 },
  { id: 'a3', name: 'HR Chatbot', status: 'degraded', uptime: 98.2, latencyMs: 720, errorRate: 2.1 },
  { id: 'a4', name: 'FinOps Agent', status: 'healthy', uptime: 99.99, latencyMs: 180, errorRate: 0.1 },
  { id: 'a5', name: 'Code Reviewer', status: 'down', uptime: 91.4, latencyMs: 0, errorRate: 18.3 },
];

export const recentEvents: SecurityEvent[] = [
  { id: 'e1', severity: 'critical', title: 'Prompt injection attempt bypassed guardrails', app: 'Support Copilot', time: '2 min ago', status: 'investigating' },
  { id: 'e2', severity: 'high', title: 'PII detected in outbound response', app: 'HR Chatbot', time: '14 min ago', status: 'open' },
  { id: 'e3', severity: 'medium', title: 'Unusual token spike from API key', app: 'Sales Assistant', time: '32 min ago', status: 'open' },
  { id: 'e4', severity: 'low', title: 'Rate-limit warning threshold reached', app: 'FinOps Agent', time: '1 hr ago', status: 'resolved' },
  { id: 'e5', severity: 'high', title: 'Tool call to external URL blocked', app: 'Code Reviewer', time: '1 hr ago', status: 'resolved' },
];