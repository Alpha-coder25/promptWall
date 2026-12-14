import { ShieldCheck, ShieldAlert, AlertTriangle } from 'lucide-react';
import { verifySummary } from '../lib/verify';
import type { AuditLog } from '@/types/audit-logs';

export default function IntegrityBanner({ logs }: { logs: AuditLog[] }) {
  const s = verifySummary(logs);
  if (s.ok) {
    return (
      <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-400">
        <ShieldCheck size={14} />
        <span>Hash chain intact — {s.verified} / {s.total} records verified.</span>
      </div>
    );
  }
  return (
    <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4">
      <div className="flex items-center gap-2 text-sm font-semibold text-red-400">
        <ShieldAlert size={16} /> Integrity anomaly detected
      </div>
      <p className="mt-1 text-xs text-red-300">
        {s.broken} record(s) failed hash verification · {s.unverified} unverified · {s.verified} verified / {s.total} total.
      </p>
      <p className="mt-1 flex items-center gap-1.5 text-[11px] text-red-300/80">
        <AlertTriangle size={12} /> Do not export this range until tampering is investigated.
      </p>
    </div>
  );
}
