import Card from '@/components/ui/Card';
import type { ApplicationRisk } from '@/types/risk-analytics';

const riskTone = (score: number) =>
  score >= 80 ? 'text-red-400' : score >= 60 ? 'text-orange-400' : score >= 40 ? 'text-yellow-400' : 'text-emerald-400';

export default function ApplicationWiseRisk({ data }: { data: ApplicationRisk[] }) {
  const sorted = [...data].sort((a, b) => b.risk_score - a.risk_score || b.total_calls - a.total_calls);
  return (
    <Card title="Agent-wise Risk" subtitle="Share of denied tool calls per agent">
      {sorted.length === 0 ? (
        <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">No agents registered.</p>
      ) : (
        <ul className="space-y-2">
          {sorted.map((a) => (
            <li key={a.id} className="rounded-md border border-[hsl(var(--border))] p-2.5">
              <div className="flex items-center justify-between gap-2">
                <p className="text-sm font-medium">{a.name}</p>
                <div className="flex items-center gap-2">
                  <span className={`text-sm font-semibold tabular-nums ${riskTone(a.risk_score)}`}>
                    {a.risk_score}
                  </span>
                  <span className="text-[11px] text-slate-500">{a.environment}</span>
                </div>
              </div>
              <div className="mt-1 flex items-center gap-3 text-[11px] text-slate-500">
                <span>{a.total_calls} tool calls</span>
                <span>{a.denied} denied</span>
                <span>
                  {a.last_activity ? new Date(a.last_activity).toLocaleTimeString() : 'no calls'}
                </span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded bg-white/5">
                <div
                  className={a.risk_score >= 80 ? 'bg-red-500' : a.risk_score >= 60 ? 'bg-orange-500' : a.risk_score >= 40 ? 'bg-yellow-500' : 'bg-emerald-500'}
                  style={{ width: `${a.risk_score}%`, height: '100%' }}
                />
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
