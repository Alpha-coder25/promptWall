export type Severity = 'low' | 'medium' | 'high' | 'critical';

export interface DetectionOverview {
  totalDetections: number;
  uniqueSignatures: number;
  falsePositiveRate: number;
  trendPct: number;
  comparePeriod: string;
}

export interface ThreatCategoryStat {
  category: string;
  count: number;
  color: string;
  deltaPct: number;
}

export interface DetectionSignal {
  id: string;
  name: string;
  category: string;
  status: 'active' | 'disabled' | 'testing';
  severity: Severity;
  confidence: number;
  description: string;
  pattern: string;
  enabled: boolean;
  detections24h: number;
}

export interface DetectionRecord {
  id: string;
  application: string;
  threatCategory: string;
  severity: Severity;
  confidence: number;
  status: 'open' | 'confirmed' | 'false-positive' | 'resolved';
  timestamp: string;
}

export interface FalsePositiveReview {
  id: string;
  signalName: string;
  application: string;
  detectionId: string;
  reportedBy: string;
  reportedAt: string;
  reason: string;
  status: 'pending' | 'accepted' | 'rejected';
}

export interface NormalizationStage {
  step: number;
  stage: string;
  value: string;
  changed: boolean;
  notes?: string;
}
