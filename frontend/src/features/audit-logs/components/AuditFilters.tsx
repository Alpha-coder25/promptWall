import { Search, Filter, Download } from 'lucide-react';
import Button from '@/components/ui/Button';
import type { AuditAction, AuditDecision, IntegrityStatus } from '@/types/audit-logs';

interface Props {
  query: string;
  onQuery: (v: string) => void;
  decision: AuditDecision | 'all';
  onDecision: (v: AuditDecision | 'all') => void;
  integrity: IntegrityStatus | 'all';
  onIntegrity: (v: IntegrityStatus | 'all') => void;
  action: AuditAction | 'all';
  onAction: (v: AuditAction | 'all') => void;
  onExport: () => void;
  count: number;
}

const decisions: (AuditDecision | 'all')[] = ['all', 'Allow', 'Block', 'Redact', 'Escalate', 'Review'];
const integrities: (IntegrityStatus | 'all')[] = ['all', 'verified', 'unverified', 'broken'];
const actions: (AuditAction | 'all')[] = [
  'all', 'request.allowed', 'request.blocked', 'request.redacted', 'request.escalated',
  'policy.published', 'policy.rolled_back', 'approval.approved', 'approval.rejected',
  'tool.authorized', 'tool.denied', 'config.updated',
];

export default function AuditFilters(props: Props) {
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[hsl(var(--border))] bg-[hsl(var(--surface))] p-3">
      <div className="flex flex-1 items-center gap-2 rounded-lg bg-[hsl(var(--surface-2))] px-3 py-1.5 min-w-[220px]">
        <Search size={14} className="text-slate-500" />
        <input
          value={props.query}
          onChange={(e) => props.onQuery(e.target.value)}
          placeholder="Search event ID, actor, application..."
          className="w-full bg-transparent text-sm placeholder:text-slate-500 focus:outline-none"
        />
      </div>

      <span className="flex items-center gap-1.5 text-[11px] text-slate-500"><Filter size={12} />Filters</span>

      <select
        value={props.action}
        onChange={(e) => props.onAction(e.target.value as any)}
        className="rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1.5 text-xs"
      >
        {actions.map((a) => <option key={a} value={a}>{a === 'all' ? 'All actions' : a}</option>)}
      </select>

      <select
        value={props.decision}
        onChange={(e) => props.onDecision(e.target.value as any)}
        className="rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1.5 text-xs"
      >
        {decisions.map((d) => <option key={d} value={d}>{d === 'all' ? 'All decisions' : d}</option>)}
      </select>

      <select
        value={props.integrity}
        onChange={(e) => props.onIntegrity(e.target.value as any)}
        className="rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1.5 text-xs"
      >
        {integrities.map((i) => <option key={i} value={i}>{i === 'all' ? 'All integrity' : i}</option>)}
      </select>

      <span className="text-[11px] text-slate-500">{props.count} results</span>

      <Button size="sm" variant="outline" icon={<Download size={13} />} onClick={props.onExport}>
        Export
      </Button>
    </div>
  );
}
