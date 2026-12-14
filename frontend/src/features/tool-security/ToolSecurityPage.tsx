import { useMemo, useState } from 'react';
import { Wrench } from 'lucide-react';
import ToolRegistry from './components/ToolRegistry';
import ToolDetail from './components/ToolDetail';
import ActionRiskSummary from './components/ActionRiskSummary';
import ExecutionHistory from './components/ExecutionHistory';
import { tools } from '@/services/mock/tool-security';

export default function ToolSecurityPage() {
  const [activeId, setActiveId] = useState(tools[0].id);
  const active = useMemo(() => tools.find((t) => t.id === activeId)!, [activeId]);

  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center gap-2">
          <Wrench size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Tool &amp; Action Security</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))]">
          Govern tool execution, arguments, and per-action authorization
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[320px_1fr]">
        <ToolRegistry activeId={activeId} onSelect={setActiveId} />

        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-[1fr_320px]">
            <ToolDetail tool={active} />
            <ActionRiskSummary />
          </div>
          <ExecutionHistory />
        </div>
      </div>
    </div>
  );
}
