import { BarChart3, RefreshCw } from 'lucide-react';
import Card from '@/components/ui/Card';
import { useFetch } from '@/lib/useFetch';
import type { RiskAnalytics } from '@/types/risk-analytics';
import ThreatTrends from './components/ThreatTrends';
import RiskDistribution from './components/RiskDistribution';
import ApplicationWiseRisk from './components/ApplicationWiseRisk';
import PolicyViolationTrends from './components/PolicyViolationTrends';
import DetectionPerformance from './components/DetectionPerformance';
import FalsePositiveRate from './components/FalsePositiveRate';
import EnforcementPerformance from './components/EnforcementPerformance';
import RequestLatency from './components/RequestLatency';

export default function RiskAnalyticsPage() {
  const { data, error, loading, reload } = useFetch<RiskAnalytics>('/admin/analytics');

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <BarChart3 size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Risk Analytics</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Real charts from requests, detections and tool calls in this project
          </p>
        </div>
        <button
          onClick={reload}
          className="flex items-center gap-1 text-sm text-slate-400 hover:text-white"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {loading && <div className="text-sm text-slate-400">Loading analytics...</div>}
      {error && <div className="text-sm text-red-400">{error}</div>}

      {!loading && !error && data && !data.has_activity && (
        <Card title="No activity yet" subtitle="Nothing has been recorded for this project">
          <p className="text-sm text-[hsl(var(--muted))]">
            Run an agent demo, for example
            <code className="mx-1 rounded bg-black/30 px-1.5 py-0.5 text-xs">python demo/llm_agents.py</code>,
            then press Refresh. Real charts appear here.
          </p>
        </Card>
      )}

      {!loading && !error && data && data.has_activity && (
        <>
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
            <div className="xl:col-span-2"><ThreatTrends data={data.trends} /></div>
            <RiskDistribution data={data.risk_distribution} />
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <ApplicationWiseRisk data={data.application_risk} />
            <PolicyViolationTrends data={data.trends} />
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <DetectionPerformance data={data.detection_volume} />
            <FalsePositiveRate data={data.block_rate} />
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <EnforcementPerformance data={data.enforcement} />
            <RequestLatency data={data.latency} />
          </div>
        </>
      )}
    </div>
  );
}
