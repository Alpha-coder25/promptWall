import { ArrowDownRight, ArrowUpRight } from 'lucide-react';
import Card from '@/components/ui/Card';
import { riskAnalytics } from '@/services/mock/risk-analytics';

const riskTone = (score: number) =>
  score >= 80 ? 'text-red-400' : score >= 60 ? 'text-orange-400' : score >= 40 ? 'text-yellow-400' : 'text-emerald-400';

export default function ApplicationWiseRisk() {
  const sorted = [...riskAnalytics.applicationRisk].sort((a, b) => b.riskScore - a.riskScore);
  return (
    <Card title="Application-wise Risk" subtitle="Ranked by current risk score">
      <ul className="space-y-2">
        {sorted.map((a) => {
          const TrendIcon = a.trendPct < 0 ? ArrowDownRight : ArrowUpRight;
          return (
            <li key={a.id} className="rounded-md border border-[hsl(var(--border))] p-2.5">
              <div className="flex items-center justify-between gap-2">
                <p className="text-sm font-medium">{a.name}</p>
                <div className="flex items-center gap-2">
                  <span className={`text-sm font-semibold tabular-nums ${riskTone(a.riskScore)}`}>{a.riskScore}</span>
                  <span className={`flex items-center gap-0.5 text-[11px] ${a.trendPct < 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                    <TrendIcon size={11} />{Math.abs(a.trendPct)}%
                  </span>
                </div>
              </div>
              <div className="mt-1 flex items-center gap-3 text-[11px] text-slate-500">
                <span>{a.requests.toLocaleString()} req</span>
                <span>{a.threats.toLocaleString()} threats</span>
                <span>{a.blocked} blocked</span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded bg-white/5">
                <div
                  className={a.riskScore >= 80 ? 'bg-red-500' : a.riskScore >= 60 ? 'bg-orange-500' : a.riskScore >= 40 ? 'bg-yellow-500' : 'bg-emerald-500'}
                  style={{ width: `${a.riskScore}%`, height: '100%' }}
                />
              </div>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
