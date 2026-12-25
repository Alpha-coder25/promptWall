import { ArrowDownRight, ArrowUpRight, Minus } from 'lucide-react';
import type { KpiMetric } from '@/types/dashboard';
import { formatNumber } from '@/utils/format';
import Card from '@/components/ui/Card';

const trendColor = (m: KpiMetric) => {
  if (!m.trendDir || m.trendDir === 'flat') return 'text-slate-400';
  const good = m.invertTrend ? m.trendDir === 'down' : m.trendDir === 'up';
  return good ? 'text-emerald-400' : 'text-red-400';
};

export default function KpiCard({ metric }: { metric: KpiMetric }) {
  const showTrend = metric.trendDir && metric.trendDir !== 'flat' && metric.trendPct !== undefined;
  const Icon = metric.trendDir === 'up' ? ArrowUpRight : metric.trendDir === 'down' ? ArrowDownRight : Minus;

  return (
    <Card className="relative overflow-hidden">
      <div className="absolute right-0 top-0 h-24 w-24 rounded-full bg-cyan-500/5 blur-2xl" />
      <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">{metric.label}</p>
      <p className="mt-2 text-3xl font-semibold tabular-nums">{formatNumber(metric.value)}</p>
      {showTrend ? (
        <div className={`mt-2 flex items-center gap-1.5 text-xs ${trendColor(metric)}`}>
          <Icon size={14} />
          <span className="font-medium">{metric.trendPct!.toFixed(1)}%</span>
          <span className="text-[hsl(var(--muted))]">{metric.comparePeriod}</span>
        </div>
      ) : (
        <p className="mt-2 text-xs text-[hsl(var(--muted))]">{metric.comparePeriod}</p>
      )}
    </Card>
  );
}
