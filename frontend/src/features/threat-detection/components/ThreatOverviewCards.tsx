import { ArrowDownRight, ArrowUpRight } from 'lucide-react';
import Card from '@/components/ui/Card';
import { overview } from '@/services/mock/threat-detection';

const Stat = ({ label, value, hint }: { label: string; value: string; hint?: string }) => (
  <Card>
    <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">{label}</p>
    <p className="mt-2 text-2xl font-semibold tabular-nums">{value}</p>
    {hint && <p className="mt-1 text-xs text-[hsl(var(--muted))]">{hint}</p>}
  </Card>
);

export default function ThreatOverviewCards() {
  const TrendIcon = overview.trendPct < 0 ? ArrowDownRight : ArrowUpRight;
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <Stat label="Total Detections" value={overview.totalDetections.toLocaleString()} hint={overview.comparePeriod} />
      <Stat label="Unique Signatures" value={String(overview.uniqueSignatures)} hint="active rules" />
      <Stat label="False Positive Rate" value={`${(overview.falsePositiveRate * 100).toFixed(1)}%`} hint="last 24h" />
      <Card>
        <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Trend</p>
        <div className={`mt-2 flex items-center gap-1.5 text-2xl font-semibold ${overview.trendPct < 0 ? 'text-emerald-400' : 'text-red-400'}`}>
          <TrendIcon size={20} />
          {overview.trendPct.toFixed(1)}%
        </div>
        <p className="mt-1 text-xs text-[hsl(var(--muted))]">{overview.comparePeriod}</p>
      </Card>
    </div>
  );
}