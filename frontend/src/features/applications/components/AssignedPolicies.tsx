import { Scale } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { ActiveRulePack } from '@/types/applications';

export default function AssignedPolicies({ rulePack }: { rulePack: ActiveRulePack | null }) {
  return (
    <Card
      title="Project Rule Pack"
      subtitle={rulePack ? `${rulePack.pack} · v${rulePack.version}` : 'No active rule pack'}
    >
      {!rulePack ? (
        <p className="text-xs text-[hsl(var(--muted))]">No active rule pack is set for this project.</p>
      ) : (
        <ul className="space-y-1.5">
          {rulePack.rules.map((rule) => (
            <li key={rule.id} className="rounded-md border border-[hsl(var(--border))] p-2 text-[11px]">
              <div className="flex items-center justify-between gap-2">
                <span className="flex min-w-0 items-center gap-1.5">
                  <Scale size={11} className="shrink-0 text-purple-400" />
                  <span className="truncate font-mono text-slate-200">{rule.id}</span>
                </span>
                <span className="shrink-0 rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">
                  {rule.action || 'unknown'}
                </span>
              </div>
              {rule.description && (
                <p className="mt-1 text-[10px] text-slate-500">{rule.description}</p>
              )}
            </li>
          ))}
          {rulePack.rules.length === 0 && (
            <li className="text-xs text-[hsl(var(--muted))]">This pack has no rules.</li>
          )}
        </ul>
      )}
    </Card>
  );
}
