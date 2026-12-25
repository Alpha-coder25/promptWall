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
import { useFetch } from '@/lib/useFetch';

export default function DashboardPage() {
  const { data: approvals } = useFetch<any>('/admin/approvals');
  const { data: alerts } = useFetch<any>('/admin/alerts');
  const { data: events } = useFetch<any>('/admin/events?limit=1');
  const { data: agents } = useFetch<any>('/admin/agents');
  const { data: tools } = useFetch<any>('/admin/tool-definitions');
  const live = [
    { label: 'Approvals', value: approvals?.approvals?.length ?? 0 },
    { label: 'Alerts', value: alerts?.alerts?.length ?? 0 },
    { label: 'Events', value: events?.count ?? 0 },
    { label: 'Agents', value: agents?.agents?.length ?? 0 },
    { label: 'Tools', value: tools?.definitions?.length ?? 0 },
  ];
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

      {/* Live counts */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {live.map((k) => (
          <div key={k.label} className="rounded-lg border border-cyan-500/30 bg-cyan-500/5 p-3">
            <div className="text-xs text-cyan-400">{k.label} (live)</div>
            <div className="text-2xl font-semibold">{k.value}</div>
          </div>
        ))}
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