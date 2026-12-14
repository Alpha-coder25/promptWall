import { BarChart3 } from 'lucide-react';
import ThreatTrends from './components/ThreatTrends';
import RiskDistribution from './components/RiskDistribution';
import ApplicationWiseRisk from './components/ApplicationWiseRisk';
import PolicyViolationTrends from './components/PolicyViolationTrends';
import DetectionPerformance from './components/DetectionPerformance';
import FalsePositiveRate from './components/FalsePositiveRate';
import EnforcementPerformance from './components/EnforcementPerformance';
import RequestLatency from './components/RequestLatency';

export default function RiskAnalyticsPage() {
  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center gap-2">
          <BarChart3 size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Risk Analytics</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))]">
          Trend analysis across threats, policies, detection quality, and latency
        </p>
      </div>

      {/* Row 1: Threats + Distribution */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="xl:col-span-2"><ThreatTrends /></div>
        <RiskDistribution />
      </div>

      {/* Row 2: App-wise risk + Violations */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ApplicationWiseRisk />
        <PolicyViolationTrends />
      </div>

      {/* Row 3: Detection perf + FP rate */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <DetectionPerformance />
        <FalsePositiveRate />
      </div>

      {/* Row 4: Enforcement perf + Latency */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <EnforcementPerformance />
        <RequestLatency />
      </div>
    </div>
  );
}
