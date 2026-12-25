import { useCallback, useEffect, useState } from 'react';
import { Download, RefreshCw } from 'lucide-react';
import Button from '@/components/ui/Button';
import Card from '@/components/ui/Card';
import KpiCard from './components/KpiCard';
import SecurityActivityTimeline from './components/SecurityActivityTimeline';
import ThreatCategoryDistribution from './components/ThreatCategoryDistribution';
import RiskScoreDistribution from './components/RiskScoreDistribution';
import EnforcementDecisionStats from './components/EnforcementDecisionStats';
import AgentActivity from './components/AgentActivity';
import RecentSecurityEvents from './components/RecentSecurityEvents';
import type { DashboardData, KpiMetric } from '@/types/dashboard';
import { api } from '@/lib/api';

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const result = await api('/admin/dashboard');
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load dashboard.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const refresh = () => {
    setRefreshing(true);
    void load();
  };

  const exportData = () => {
    if (!data) return;
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    link.href = url;
    link.download = `custos-dashboard-${stamp}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  const counts = data?.counts;
  const live = counts
    ? [
        { label: 'Allowed', value: counts.allowed },
        { label: 'Sanitized', value: counts.sanitized },
        { label: 'Tool calls', value: counts.tool_calls },
        { label: 'Open alerts', value: counts.alerts_open },
        { label: 'Agents', value: counts.agents },
      ]
    : [];

  const kpis: KpiMetric[] = counts
    ? [
        { id: 'requests', label: 'Total AI Requests', value: counts.requests, comparePeriod: 'all recorded activity', intent: 'neutral' },
        { id: 'threats', label: 'Threats Detected', value: counts.threat_requests, comparePeriod: 'requests with detections', intent: 'warn' },
        { id: 'blocked', label: 'Requests Blocked', value: counts.blocked, comparePeriod: 'blocked by Custos', intent: 'warn' },
        { id: 'approvals', label: 'Pending Approvals', value: counts.approvals_pending, comparePeriod: 'waiting for a decision', intent: 'warn' },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Dashboard</h1>
          <p className="text-sm text-[hsl(var(--muted))]">
            Real activity from this project. Data comes from the Custos API.
            {data?.generated_at && (
              <span> Updated {new Date(data.generated_at).toLocaleTimeString()}.</span>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" icon={<RefreshCw size={14} className={refreshing ? 'animate-spin' : ''} />} onClick={refresh} disabled={refreshing}>
            Refresh
          </Button>
          <Button icon={<Download size={14} />} onClick={exportData} disabled={!data}>
            Export
          </Button>
        </div>
      </div>

      {loading && <div className="text-sm text-slate-400">Loading dashboard...</div>}
      {error && (
        <Card>
          <p className="text-sm text-red-400">{error}</p>
          <button onClick={refresh} className="mt-2 text-xs text-cyan-400 hover:underline">
            Try again
          </button>
        </Card>
      )}

      {!loading && !error && data && !data.has_activity && (
        <Card title="No activity yet" subtitle="Nothing has been sent through Custos for this project">
          <p className="text-sm text-[hsl(var(--muted))]">
            This page shows only real data. Run the agent demo, for example
            <code className="mx-1 rounded bg-black/30 px-1.5 py-0.5 text-xs">python demo/llm_agents.py</code>
            or
            <code className="mx-1 rounded bg-black/30 px-1.5 py-0.5 text-xs">python demo/workflow.py</code>,
            then press Refresh. Requests, detections, tool decisions and approvals appear here.
          </p>
        </Card>
      )}

      {!loading && !error && data && data.has_activity && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            {live.map((k) => (
              <div key={k.label} className="rounded-lg border border-cyan-500/30 bg-cyan-500/5 p-3">
                <div className="text-xs text-cyan-400">{k.label}</div>
                <div className="text-2xl font-semibold">{k.value}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {kpis.map((k) => <KpiCard key={k.id} metric={k} />)}
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
            <div className="xl:col-span-2"><SecurityActivityTimeline data={data.timeline} /></div>
            <ThreatCategoryDistribution data={data.categories} />
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <RiskScoreDistribution data={data.risk_buckets} />
            <EnforcementDecisionStats data={data.enforcement} />
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <AgentActivity agents={data.agents} />
            <RecentSecurityEvents events={data.recent_events} />
          </div>
        </>
      )}
    </div>
  );
}
