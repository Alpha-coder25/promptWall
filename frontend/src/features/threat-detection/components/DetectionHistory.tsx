import { useMemo, useState } from 'react';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import type { DetectionRecord, Severity } from '@/types/threat-detection';

const sevTone: Record<Severity, 'critical' | 'high' | 'medium' | 'low'> = {
  critical: 'critical', high: 'high', medium: 'medium', low: 'low',
};

const decisionTone: Record<string, string> = {
  block: 'text-red-400',
  sanitize: 'text-yellow-400',
  allow: 'text-emerald-400',
};

export default function DetectionHistory({ records }: { records: DetectionRecord[] }) {
  const [sev, setSev] = useState<'all' | Severity>('all');
  const filtered = useMemo(
    () => (sev === 'all' ? records : records.filter((r) => r.severity === sev)),
    [records, sev],
  );

  return (
    <Card
      title="Detection History"
      subtitle={`${filtered.length} records`}
      action={
        <select
          value={sev}
          onChange={(e) => setSev(e.target.value as any)}
          className="rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1 text-xs"
        >
          <option value="all">All severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      }
    >
      <div className="max-h-96 overflow-y-auto">
        {filtered.length === 0 ? (
          <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">No matching detections.</p>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[hsl(var(--surface))] text-[11px] uppercase tracking-wider text-[hsl(var(--muted))]">
              <tr className="border-b border-[hsl(var(--border))]">
                <th className="py-2">Category</th>
                <th className="py-2">Request</th>
                <th className="py-2">Signal</th>
                <th className="py-2">Layer</th>
                <th className="py-2">Severity</th>
                <th className="py-2">Score</th>
                <th className="py-2">Decision</th>
                <th className="py-2">Time</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => (
                <tr key={r.id} className="border-b border-[hsl(var(--border))]/60 hover:bg-white/5">
                  <td className="py-2">{r.category}</td>
                  <td className="py-2 font-mono text-[11px] text-cyan-400">{r.request_id.slice(0, 8)}</td>
                  <td className="max-w-[140px] truncate py-2 font-mono text-[11px] text-slate-400">
                    {r.signal || '—'}
                  </td>
                  <td className="py-2 text-slate-300">{r.layer}</td>
                  <td className="py-2"><Badge tone={sevTone[r.severity]}>{r.severity}</Badge></td>
                  <td className="py-2 tabular-nums">{Math.round(r.score * 100)}%</td>
                  <td className={`py-2 capitalize ${decisionTone[r.decision] || 'text-slate-300'}`}>
                    {r.decision}
                  </td>
                  <td className="py-2 text-slate-500">{new Date(r.created_at).toLocaleTimeString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </Card>
  );
}
