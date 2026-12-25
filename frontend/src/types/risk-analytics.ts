export type TrendPoint = {
  date: string;
  requests: number;
  threats: number;
  blocked: number;
  violations: number;
};

export type RiskBucket = {
  bucket: string;
  count: number;
};

export type ApplicationRisk = {
  id: string;
  name: string;
  environment: string;
  status: string;
  total_calls: number;
  denied: number;
  risk_score: number;
  last_activity: string | null;
};

export type DetectionVolumePoint = {
  date: string;
  detections: number;
  flagged_requests: number;
  blocked: number;
};

export type BlockRatePoint = {
  date: string;
  requests: number;
  blocked: number;
  rate: number | null;
};

export type EnforcementCount = {
  decision: string;
  count: number;
};

export type LatencyPoint = {
  bucket: string;
  count: number;
};

export interface RiskAnalytics {
  generated_at: string;
  has_activity: boolean;
  totals: {
    requests: number;
    detections: number;
    tool_calls: number;
    agents: number;
  };
  trends: TrendPoint[];
  detection_volume: DetectionVolumePoint[];
  block_rate: BlockRatePoint[];
  risk_distribution: RiskBucket[];
  application_risk: ApplicationRisk[];
  enforcement: EnforcementCount[];
  latency: LatencyPoint[];
}
