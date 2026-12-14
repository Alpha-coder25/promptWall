import { Download, RefreshCw } from 'lucide-react';
import Button from '@/components/ui/Button';
import KpiCard from './components/KpiCard';
import SecurityActivityTimeline from './components/SecurityActivityTimeline';
import ThreatCategoryDistribution from './components/ThreatCategoryDistribution';
import RiskScoreDistribution from './components/RiskScoreDistribution';
import EnforcementDecisionStats from './components/EnforcementDecisionStats';
import ApplicationHealth from './components/ApplicationHealth';
import RecentSecurityEvents from './components/RecentSecurityEvents';
import { kpis } from '@/services/mock/dashboard';

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Dashboard</h1>
          <p className="text-sm text-[hsl(var(--muted))]">
            Security posture across all AI applications
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" icon={<RefreshCw size={14} />}>Refresh</Button>
          <Button icon={<Download size={14} />}>Export</Button>
        </div>
      </div>

      {/* KPI grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((k) => <KpiCard key={k.id} metric={k} />)}
      </div>

      {/* Timeline + Category */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="xl:col-span-2"><SecurityActivityTimeline /></div>
        <ThreatCategoryDistribution />
      </div>

      {/* Risk + Enforcement */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <RiskScoreDistribution />
        <EnforcementDecisionStats />
      </div>

      {/* Health + Events */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ApplicationHealth />
        <RecentSecurityEvents />
      </div>
    </div>
  );
}