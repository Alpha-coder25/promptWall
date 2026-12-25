import { BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, Cell } from 'recharts';
import Card from '@/components/ui/Card';
import type { LatencyPoint } from '@/types/risk-analytics';

const color = (i: number) => ['#22c55e', '#84cc16', '#facc15', '#f97316', '#ef4444'][i] ?? '#64748b';

export default function RequestLatency({ data }: { data: LatencyPoint[] }) {
  const total = data.reduce((a, l) => a + l.count, 0);
  const fast = data
    .filter((l) => l.bucket === '<100ms' || l.bucket === '100-250ms')
    .reduce((a, l) => a + l.count, 0);
  const pct = total > 0 ? ((fast / total) * 100).toFixed(1) : '0.0';

  return (
    <Card
      title="Request Latency"
      subtitle={total > 0 ? `${pct}% of requests under 250ms` : 'No requests recorded'}
    >
      {total === 0 ? (
        <p className="flex h-52 items-center justify-center text-sm text-[hsl(var(--muted))]">
          No requests recorded.
        </p>
      ) : (
        <div className="h-52 w-full">
          <ResponsiveContainer>
            <BarChart data={data}>
              <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="bucket" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="count" isAnimationActive={false} radius={[6, 6, 0, 0]}>
                {data.map((_, i) => <Cell key={i} fill={color(i)} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  );
}
