import { ShieldCheck } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { Application } from '@/types/applications';

export default function SecurityProfilePanel({ app }: { app: Application }) {
  return (
    <Card title="Granted Permissions" subtitle={`${app.permissions.length} active grants`}>
      {app.permissions.length === 0 ? (
        <p className="text-xs text-[hsl(var(--muted))]">
          No permissions granted. The gate denies all tool calls by default.
        </p>
      ) : (
        <ul className="space-y-1.5">
          {app.permissions.map((p) => (
            <li key={`${p.tool}-${p.action}`} className="rounded-md border border-[hsl(var(--border))] p-2 text-[11px]">
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-mono text-slate-200">
                  <ShieldCheck size={11} className="text-emerald-400" />
                  {p.tool}
                </span>
                <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">
                  {p.action}
                </span>
              </div>
              <p className="mt-1 text-[10px] text-slate-500">
                data scope: {p.data_scope.length > 0 ? p.data_scope.join(', ') : 'all stated in grant'}
              </p>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
