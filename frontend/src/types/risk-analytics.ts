export type TrendPoint = {
  date: string;          // YYYY-MM-DD
  threats: number;
  blocked: number;
  violations: number;
};

export type RiskBucket = {
  bucket: string;        // '0-20' etc
  count: number;
};

export type ApplicationRisk = {
  id: string;
  name: string;
  riskScore: number;     // 0-100
  requests: number;
  threats: number;
  blocked: number;
  trendPct: number;
};

export type DetectionPerf = {
  date: string;
  precision: number;     // 0-1
  recall: number;        // 0-1
  f1: number;            // 0-1
};

export type FalsePositivePoint = {
  date: string;
  rate: number;          // 0-1
};

export type EnforcementPerf = {
  decision: 'Allow' | 'Block' | 'Redact' | 'Escalate' | 'Review';
  total: number;
  correct: number;
  accuracy: number;      // 0-1
};

export type LatencyPoint = {
  bucket: string;        // '<100ms' etc
  count: number;
};

export interface RiskAnalytics {
  trends: TrendPoint[];
  riskDistribution: RiskBucket[];
  applicationRisk: ApplicationRisk[];
  detectionPerf: DetectionPerf[];
  falsePositiveRate: FalsePositivePoint[];
  enforcementPerf: EnforcementPerf[];
  latency: LatencyPoint[];
}
