import type { RiskAnalytics } from '@/types/risk-analytics';

const days = 14;
const dates = Array.from({ length: days }, (_, i) =>
  new Date(Date.now() - (days - 1 - i) * 86_400_000).toISOString().slice(0, 10),
);

export const riskAnalytics: RiskAnalytics = {
  trends: dates.map((date, i) => ({
    date,
    threats: 180 + Math.round(Math.sin(i / 2) * 60) + Math.round(Math.random() * 40),
    blocked: 60 + Math.round(Math.cos(i / 3) * 20) + Math.round(Math.random() * 20),
    violations: 40 + Math.round(Math.sin(i / 4) * 15) + Math.round(Math.random() * 15),
  })),

  riskDistribution: [
    { bucket: '0-20', count: 82300 },
    { bucket: '21-40', count: 31100 },
    { bucket: '41-60', count: 9400 },
    { bucket: '61-80', count: 3400 },
    { bucket: '81-100', count: 1200 },
  ],

  applicationRisk: [
    { id: 'a1', name: 'Support Copilot', riskScore: 78, requests: 412000, threats: 1240, blocked: 420, trendPct: 8.2 },
    { id: 'a2', name: 'Sales Assistant', riskScore: 65, requests: 388000, threats: 890, blocked: 330, trendPct: -2.4 },
    { id: 'a3', name: 'HR Chatbot', riskScore: 84, requests: 156000, threats: 610, blocked: 290, trendPct: 12.9 },
    { id: 'a4', name: 'FinOps Agent', riskScore: 42, requests: 240000, threats: 430, blocked: 120, trendPct: -5.1 },
    { id: 'a5', name: 'Code Reviewer', riskScore: 71, requests: 108000, threats: 251, blocked: 87, trendPct: 3.6 },
  ],

  detectionPerf: dates.map((date, i) => {
    const precision = 0.88 + Math.sin(i / 4) * 0.04;
    const recall = 0.82 + Math.cos(i / 3) * 0.05;
    return {
      date,
      precision: +precision.toFixed(3),
      recall: +recall.toFixed(3),
      f1: +((2 * precision * recall) / (precision + recall)).toFixed(3),
    };
  }),

  falsePositiveRate: dates.map((date, i) => ({
    date,
    rate: +(0.035 + Math.sin(i / 3) * 0.008 + Math.random() * 0.005).toFixed(4),
  })),

  enforcementPerf: [
    { decision: 'Allow', total: 1238000, correct: 1236500, accuracy: 0.9988 },
    { decision: 'Block', total: 1187, correct: 1142, accuracy: 0.9621 },
    { decision: 'Redact', total: 4300, correct: 4210, accuracy: 0.9791 },
    { decision: 'Escalate', total: 890, correct: 812, accuracy: 0.9124 },
    { decision: 'Review', total: 2200, correct: 2051, accuracy: 0.9323 },
  ],

  latency: [
    { bucket: '<100ms', count: 812000 },
    { bucket: '100-250ms', count: 341000 },
    { bucket: '250-500ms', count: 92000 },
    { bucket: '500-1000ms', count: 14800 },
    { bucket: '>1000ms', count: 2200 },
  ],
};
