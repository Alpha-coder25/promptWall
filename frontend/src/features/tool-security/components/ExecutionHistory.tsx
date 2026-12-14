import { useMemo, useState } from 'react';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { executionHistory } from '@/services/mock/tool-security';
import { outcomeTheme } from '../lib/riskTheme';

const riskColor = (score: number) =>
  score >= 80 ? 'text-red-400' : score >= 60 ? 'text-orange-400' : score >= 40 ? 'text-yellow-400' : 'text-emerald-400';

export default function ExecutionHistory() {
  const [outcome, setOutcome] = useState<'all' | 'success' | 'denied' | 'error' | 'blocked'>('all');
  const filtered = useMemo(
    () => (outcome === 'all' ? executionHistory : executionHistory.filter((r) => r.outcome === outcome)),
    [outcome],
  );

  return (
    <Card
      title="Execution History"
      subtitle={`${filtered.length} records`}
      action={
        <select
          value={outcome}
          onChange={(e) => setOutcome(e.target.value as any)}
          className="rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1 text-xs"
        >
          <option value="all">All outcomes</option>
          <option value="success">Success</option>
          <option value="denied">Denied</option>
          <option value="error">Error</option>
          <option value="blocked">Blocked</option>
        </select>
      }
    >
      <div className="max-h-96 overflow-y-auto">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-[hsl(var(--surface))] text-[11px] uppercase tracking-wider text-[hsl(var(--muted))]">
            <tr className="border-b border-[hsl(var(--border))]">
              <th className="py-2">ID</th>
              <th className="py-2">Tool</th>
              <th className="py-2">Agent / App</th>
              <th className="py-2">Args</th>
              <th className="py-2">Outcome</th>
              <th className="py-2">Risk</th>
              <th className="py-2">Latency</th>
              <th className="py-2">Time</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr key={r.id} className="border-b border-[hsl(var(--border))]/60 hover:bg-white/5">
                <td className="py-2 font-mono text-[11px] text-cyan-400">{r.id}</td>
                <td className="py-2 font-mono text-[11px] text-sky-300">{r.toolName}</td>
                <td className="py-2"><p>{r.agent}</p><p className="text-[10px] text-slate-500">{r.application}</p></td>
                <td className="py-2 max-w-[220px] truncate font-mono text-[11px] text-slate-400">{r.args}</td>
                <td className={`py-2 capitalize ${outcomeTheme[r.outcome]}`}>{r.outcome}</td>
                <td className={`py-2 tabular-nums ${riskColor(r.riskScore)}`}>{r.riskScore}</td>
                <td className="py-2 tabular-nums text-slate-400">{r.latencyMs}ms</td>
                <td className="py-2 text-slate-500">{new Date(r.timestamp).toLocaleTimeString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
