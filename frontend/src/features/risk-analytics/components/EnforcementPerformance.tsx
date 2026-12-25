import Card from '@/components/ui/Card';
import type { EnforcementCount } from '@/types/risk-analytics';

const decisionTone: Record<string, string> = {
  Allow: 'text-emerald-400',
  Sanitize: 'text-yellow-400',
  Block: 'text-red-400',
};

export default function EnforcementPerformance({ data }: { data: EnforcementCount[] }) {
  const total = data.reduce((sum, item) => sum + item.count, 0);
  return (
    <Card title="Enforcement Decisions" subtitle="Real model-request decisions in this project">
      <ul className="space-y-2">
        {data.map((e) => {
          const share = total > 0 ? e.count / total : 0;
          return (
            <li key={e.decision} className="rounded-md border border-[hsl(var(--border))] p-2.5">
              <div className="flex items-center justify-between">
                <span className={`text-xs font-medium ${decisionTone[e.decision] || 'text-slate-300'}`}>
                  {e.decision}
                </span>
                <span className="text-xs tabular-nums text-slate-300">
                  {(share * 100).toFixed(1)}%
                </span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded bg-white/5">
                <div
                  className={e.decision === 'Block' ? 'bg-red-500' : e.decision === 'Sanitize' ? 'bg-yellow-500' : 'bg-emerald-500'}
                  style={{ width: `${share * 100}%`, height: '100%' }}
                />
              </div>
              <p className="mt-1 text-[11px] text-slate-500">
                {e.count.toLocaleString()} of {total.toLocaleString()} requests
              </p>
            </li>
          );
        })}
        {total === 0 && (
          <li className="py-4 text-center text-xs text-[hsl(var(--muted))]">No requests recorded.</li>
        )}
      </ul>
    </Card>
  );
}
