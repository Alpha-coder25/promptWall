import Card from '@/components/ui/Card';
import { riskAnalytics } from '@/services/mock/risk-analytics';

const decisionTone: Record<string, string> = {
  Allow: 'text-emerald-400',
  Block: 'text-red-400',
  Redact: 'text-yellow-400',
  Escalate: 'text-purple-400',
  Review: 'text-cyan-400',
};

export default function EnforcementPerformance() {
  return (
    <Card title="Enforcement Performance" subtitle="Accuracy by decision type">
      <ul className="space-y-2">
        {riskAnalytics.enforcementPerf.map((e) => (
          <li key={e.decision} className="rounded-md border border-[hsl(var(--border))] p-2.5">
            <div className="flex items-center justify-between">
              <span className={`text-xs font-medium ${decisionTone[e.decision]}`}>{e.decision}</span>
              <span className="text-xs tabular-nums text-slate-300">{(e.accuracy * 100).toFixed(2)}%</span>
            </div>
            <div className="mt-1.5 h-1.5 overflow-hidden rounded bg-white/5">
              <div
                className={e.accuracy >= 0.97 ? 'bg-emerald-500' : e.accuracy >= 0.93 ? 'bg-yellow-500' : 'bg-red-500'}
                style={{ width: `${e.accuracy * 100}%`, height: '100%' }}
              />
            </div>
            <p className="mt-1 text-[11px] text-slate-500">
              {e.correct.toLocaleString()} correct / {e.total.toLocaleString()} total
            </p>
          </li>
        ))}
      </ul>
    </Card>
  );
}
