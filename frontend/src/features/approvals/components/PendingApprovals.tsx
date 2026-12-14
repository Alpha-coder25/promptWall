import { AlertTriangle, Clock } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { ApprovalRequest } from '@/types/approvals';
import { ApprovalChip, ExecutionChip } from './StatusChip';
import { riskTheme } from '../lib/statusTheme';
import { formatRelative, isExpiringSoon } from '../lib/time';

interface Props {
  items: ApprovalRequest[];
  activeId?: string;
  onSelect: (id: string) => void;
}

export default function PendingApprovals({ items, activeId, onSelect }: Props) {
  const pending = items.filter((i) => i.approvalStatus === 'pending');
  return (
    <Card title="Pending Approvals" subtitle={`${pending.length} awaiting decision`}>
      {pending.length === 0 && (
        <p className="rounded-md border border-dashed border-[hsl(var(--border))] p-6 text-center text-xs text-slate-500">
          No pending approvals 🎉
        </p>
      )}
      <ul className="space-y-2">
        {pending.map((a) => {
          const active = a.id === activeId;
          const soon = isExpiringSoon(a.expiresAt);
          return (
            <li key={a.id}>
              <button
                onClick={() => onSelect(a.id)}
                className={`w-full rounded-lg border px-3 py-2.5 text-left transition-colors ${
                  active ? 'border-cyan-500/40 bg-cyan-500/10' : 'border-[hsl(var(--border))] hover:bg-white/5'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] text-cyan-400">{a.id}</span>
                  <span className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[10px] uppercase ${riskTheme[a.riskLevel]}`}>
                    {a.riskLevel} · {a.riskScore}
                  </span>
                </div>
                <p className="mt-1 truncate text-sm font-medium">{a.requestedAction}</p>
                <p className="truncate text-[11px] text-slate-500">{a.application} · {a.requestingAgent}</p>
                <div className="mt-1.5 flex items-center justify-between">
                  <span className={`inline-flex items-center gap-1 text-[11px] ${soon ? 'text-red-400' : 'text-slate-500'}`}>
                    {soon ? <AlertTriangle size={11} /> : <Clock size={11} />}
                    expires {formatRelative(a.expiresAt)}
                  </span>
                  <span className="text-[11px] text-slate-500">{formatRelative(a.createdAt)}</span>
                </div>
              </button>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
