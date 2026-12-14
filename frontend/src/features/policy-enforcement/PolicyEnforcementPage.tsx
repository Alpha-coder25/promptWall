import { Scale } from 'lucide-react';
import Card from '@/components/ui/Card';

export default function PolicyEnforcementPage() {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2"><Scale size={18} className="text-cyan-400" /><h1 className="text-xl font-semibold">Policy Enforcement</h1></div>
      <p className="text-sm text-[hsl(var(--muted))]">Manage enforcement policies, simulation, and version history.</p>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card title="Active Policies" subtitle="4 policies currently enforced">
          <ul className="space-y-2 text-sm"><li className="rounded-lg border border-[hsl(var(--border))] p-3">Prompt Injection Guard <span className="float-right text-emerald-400">Enabled</span></li><li className="rounded-lg border border-[hsl(var(--border))] p-3">Sensitive Data Block <span className="float-right text-emerald-400">Enabled</span></li></ul>
        </Card>
        <Card title="Policy Simulation" subtitle="Validate policy behavior before publishing">
          <p className="text-sm text-[hsl(var(--muted))]">Simulation workspace ready.</p>
        </Card>
      </div>
    </div>
  );
}
