import { Scale } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { AssignedPolicy } from '@/types/applications';

export default function AssignedPolicies({ policies }: { policies: AssignedPolicy[] }) {
  return (
    <Card title="Assigned Policies" subtitle={`${policies.length} active`}>
      <ul className="space-y-1.5">
        {policies.map((p) => (
          <li key={p.id} className="flex items-center justify-between gap-2 rounded-md border border-[hsl(var(--border))] p-2 text-[11px]">
            <div className="flex min-w-0 items-center gap-2">
              <Scale size={12} className="shrink-0 text-purple-400" />
              <div className="min-w-0">
                <p className="truncate text-slate-200">{p.name}</p>
                <p className="font-mono text-[10px] text-slate-500">{p.id}</p>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-1.5">
              <span className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">{p.version}</span>
              <span className={`rounded px-1.5 py-0.5 text-[10px] uppercase ${
                p.status === 'published' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-yellow-500/10 text-yellow-400'
              }`}>{p.status}</span>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
