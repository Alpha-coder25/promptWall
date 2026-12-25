import { ArrowDownRight, ArrowUpRight } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { DetectionOverview } from '@/types/threat-detection';

const Stat = ({ label, value, hint }: { label: string; value: string; hint?: string }) => (
  <Card>
    <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">{label}</p>
    <p className="mt-2 text-2xl font-semibold tabular-nums">{value}</p>
    {hint && <p className="mt-1 text-xs text-[hsl(var(--muted))]">{hint}</p>}
  </Card>
);

export default function ThreatOverviewCards({ overview }: { overview: DetectionOverview }) {
  const trend = overview.trend_pct;
  const TrendIcon = trend !== null && trend < 0 ? ArrowDownRight : ArrowUpRight;
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <Stat
        label="Total Detections"
        value={overview.total_detections.toLocaleString()}
        hint="all recorded activity"
      />
      <Stat
        label="Observed Signals"
        value={String(overview.unique_signatures)}
        hint="distinct detector signals"
      />
      <Stat
        label="Flagged Requests"
        value={overview.flagged_requests.toLocaleString()}
        hint={`${overview.blocked_requests} blocked`}
      />
      <Card>
        <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Trend</p>
        {trend === null ? (
          <p className="mt-2 text-sm text-slate-400">No prior 24h data</p>
        ) : (
          <div
            className={`mt-2 flex items-center gap-1.5 text-2xl font-semibold ${
              trend < 0 ? 'text-emerald-400' : 'text-red-400'
            }`}
          >
            <TrendIcon size={20} />
            {trend.toFixed(1)}%
          </div>
        )}
        <p className="mt-1 text-xs text-[hsl(var(--muted))]">{overview.compare_period}</p>
      </Card>
    </div>
  );
}
