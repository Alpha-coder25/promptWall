import { AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from 'recharts';
import Card from '@/components/ui/Card';
import type { BlockRatePoint } from '@/types/risk-analytics';

export default function FalsePositiveRate({ data }: { data: BlockRatePoint[] }) {
  const valid = data.filter((d) => d.rate !== null);
  const latest = valid.length > 0 ? valid[valid.length - 1].rate : null;
  const totalRequests = data.reduce((sum, d) => sum + d.requests, 0);

  return (
    <Card
      title="Block Rate"
      subtitle={
        totalRequests === 0
          ? 'No requests recorded in the last 14 days'
          : `Latest: ${((latest ?? 0) * 100).toFixed(2)}% of requests blocked`
      }
    >
      {totalRequests === 0 ? (
        <p className="flex h-52 items-center justify-center text-sm text-[hsl(var(--muted))]">
          No requests recorded.
        </p>
      ) : (
        <div className="h-52 w-full">
          <ResponsiveContainer>
            <AreaChart data={data}>
              <defs>
                <linearGradient id="fp" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#f59e0b" stopOpacity={0.5} />
                  <stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => v.slice(5)} />
              <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} />
              <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} formatter={(v) => (v === null ? 'no requests' : `${(Number(v) * 100).toFixed(2)}%`)} />
              <Area type="monotone" isAnimationActive={false} dataKey="rate" stroke="#f59e0b" fill="url(#fp)" name="Block rate" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  );
}
