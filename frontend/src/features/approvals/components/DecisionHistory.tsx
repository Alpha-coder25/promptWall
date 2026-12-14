import Card from '@/components/ui/Card';
import type { DecisionHistoryItem } from '@/types/approvals';
import { ExecutionChip } from './StatusChip';
import { formatRelative } from '../lib/time';

const actionTone: Record<string, string> = {
  approved: 'text-emerald-400',
  rejected: 'text-red-400',
  expired: 'text-slate-400',
};

export default function DecisionHistory({ items }: { items: DecisionHistoryItem[] }) {
  return (
    <Card title="Decision History" subtitle="Approval actions and their execution context">
      <ul className="space-y-1.5">
        {items.map((h) => (
          <li key={h.id} className="rounded-md border border-[hsl(var(--border))] p-2.5 text-xs">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="font-mono text-[11px] text-cyan-400">{h.approvalId}</span>
                <span className={`font-semibold capitalize ${actionTone[h.action]}`}>{h.action}</span>
              </div>
              <span className="text-[11px] text-slate-500">{formatRelative(h.at)}</span>
            </div>
            <p className="mt-0.5 text-[11px] text-slate-400">by {h.actor}{h.note ? ` — “${h.note}”` : ''}</p>
            <div className="mt-1.5 flex items-center gap-1.5 text-[10px] text-slate-500">
              execution at decision: <ExecutionChip status={h.executionStatusAtDecision} />
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
