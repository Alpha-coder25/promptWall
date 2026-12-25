export type Severity = 'low' | 'medium' | 'high' | 'critical';

export interface DetectionOverview {
  total_detections: number;
  unique_signatures: number;
  flagged_requests: number;
  blocked_requests: number;
  trend_pct: number | null;
  compare_period: string;
}

export interface ThreatCategoryStat {
  category: string;
  count: number;
  color: string;
  delta_pct: number | null;
}

export interface ObservedSignal {
  id: string;
  name: string;
  category: string;
  detector_version: string;
  layer: string;
  count: number;
  last_seen: string | null;
}

export interface DetectionRecord {
  id: string;
  request_id: string;
  category: string;
  layer: string;
  score: number;
  severity: Severity;
  signal?: string | null;
  preview?: string | null;
  detector_version: string;
  decision: 'allow' | 'sanitize' | 'block';
  created_at: string;
}

export interface NormalizationStage {
  step: number;
  stage: string;
  value: string;
  changed: boolean;
  notes?: string;
}

export interface LayerCount {
  layer: string;
  count: number;
}

export interface DetectionData {
  generated_at: string;
  has_activity: boolean;
  overview: DetectionOverview;
  categories: ThreatCategoryStat[];
  history: DetectionRecord[];
  layers: LayerCount[];
  signals: ObservedSignal[];
  normalization: {
    request_id: string | null;
    stages: NormalizationStage[];
  };
}
