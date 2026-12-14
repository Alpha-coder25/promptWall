import { useMemo, useState } from 'react';
import { AppWindow } from 'lucide-react';
import ApplicationList from './components/ApplicationList';
import ApplicationIdentity from './components/ApplicationIdentity';
import SecurityProfilePanel from './components/SecurityProfilePanel';
import AssignedPolicies from './components/AssignedPolicies';
import HealthStatusPanel from './components/HealthStatusPanel';
import RequestActivity from './components/RequestActivity';
import { applications } from '@/services/mock/applications';

export default function ApplicationsPage() {
  const [activeId, setActiveId] = useState(applications[0].id);
  const active = useMemo(() => applications.find((a) => a.id === activeId)!, [activeId]);

  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center gap-2">
          <AppWindow size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Applications &amp; Agents</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))]">
          Security identity and configuration of registered AI applications
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[300px_1fr]">
        <ApplicationList applications={applications} activeId={activeId} onSelect={setActiveId} />

        <div className="space-y-4">
          <ApplicationIdentity app={active} />
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <SecurityProfilePanel profile={active.securityProfile} />
            <AssignedPolicies policies={active.assignedPolicies} />
            <HealthStatusPanel app={active} />
          </div>
          <RequestActivity data={active.activity} />
        </div>
      </div>
    </div>
  );
}
