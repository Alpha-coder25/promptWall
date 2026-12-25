import { useState } from 'react';
import { AppWindow, RefreshCw } from 'lucide-react';
import Card from '@/components/ui/Card';
import { useFetch } from '@/lib/useFetch';
import ApplicationList from './components/ApplicationList';
import ApplicationIdentity from './components/ApplicationIdentity';
import SecurityProfilePanel from './components/SecurityProfilePanel';
import AssignedPolicies from './components/AssignedPolicies';
import HealthStatusPanel from './components/HealthStatusPanel';
import RequestActivity from './components/RequestActivity';
import type { ApplicationsData } from '@/types/applications';

export default function ApplicationsPage() {
  const { data, error, loading, reload } = useFetch<ApplicationsData>('/admin/applications');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const applications = data?.applications ?? [];
  const active = applications.find((a) => a.id === selectedId) ?? applications[0];
  const rulePack = data?.active_rule_pack ?? null;

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <AppWindow size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Applications &amp; Agents</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Real agents, tool permissions and activity in this project
          </p>
        </div>
        <button
          onClick={reload}
          className="flex items-center gap-1 text-sm text-slate-400 hover:text-white"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {loading && <div className="text-sm text-slate-400">Loading applications...</div>}
      {error && <div className="text-sm text-red-400">{error}</div>}

      {!loading && !error && data && !data.has_activity && (
        <Card title="No agents registered" subtitle="No agents exist for this project">
          <p className="text-sm text-[hsl(var(--muted))]">
            Register agents with the demo or API, then press Refresh.
          </p>
        </Card>
      )}

      {!loading && !error && active && (
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-[300px_1fr]">
          <ApplicationList
            applications={applications}
            activeId={active.id}
            onSelect={setSelectedId}
          />

          <div className="space-y-4">
            <ApplicationIdentity app={active} />
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
              <SecurityProfilePanel app={active} />
              <AssignedPolicies rulePack={rulePack} />
              <HealthStatusPanel app={active} />
            </div>
            <RequestActivity data={active.activity} />
          </div>
        </div>
      )}
    </div>
  );
}
