import { useMemo, useState } from 'react';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { history } from '@/services/mock/threat-detection';
import type { Severity } from '@/types/threat-detection';

const sevTone: Record<Severity, 'critical' | 'high' | 'medium' | 'low'> = {
  critical: 'critical', high: 'high', medium: 'medium', low: 'low',
};

export default function DetectionHistory() {
  const [sev, setSev] = useState<'all' | Severity>('all');
  const filtered = useMemo(
    () => (sev === 'all' ? history : history.filter((h) => h.severity === sev)),
    [sev],
  );

  return (
    <Card
      title="Detection History"
      subtitle="Recent detection engine outputs"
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
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-[hsl(var(--surface))] text-[11px] uppercase tracking-wider text-[hsl(var(--muted))]">
            <tr className="border-b border-[hsl(var(--border))]">
              <th className="py-2">Detection</th>
              <th className="py-2">Application</th>
              <th className="py-2">Category</th>
              <th className="py-2">Severity</th>
              <th className="py-2">Confidence</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr key={r.id} className="border-b border-[hsl(var(--border))]/60 hover:bg-white/5">
                <td className="py-2 font-mono text-[11px] text-cyan-400">{r.id}</td>
                <td className="py-2">{r.application}</td>
                <td className="py-2 text-slate-300">{r.threatCategory}</td>
                <td className="py-2"><Badge tone={sevTone[r.severity]}>{r.severity}</Badge></td>
                <td className="py-2 tabular-nums">{(r.confidence * 100).toFixed(0)}%</td>
                <td className="py-2">
                  <span className={`capitalize ${
                    r.status === 'confirmed' ? 'text-emerald-400'
                    : r.status === 'false-positive' ? 'text-yellow-400'
                    : r.status === 'resolved' ? 'text-slate-400'
                    : 'text-cyan-400'
                  }`}>{r.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}