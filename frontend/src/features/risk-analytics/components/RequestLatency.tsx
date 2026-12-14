import { BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, Cell } from 'recharts';
import Card from '@/components/ui/Card';
import { riskAnalytics } from '@/services/mock/risk-analytics';

const color = (i: number) => ['#22c55e', '#84cc16', '#facc15', '#f97316', '#ef4444'][i] ?? '#64748b';

export default function RequestLatency() {
  const total = riskAnalytics.latency.reduce((a, l) => a + l.count, 0);
  const fast = riskAnalytics.latency
    .filter((l) => l.bucket === '<100ms' || l.bucket === '100-250ms')
    .reduce((a, l) => a + l.count, 0);
  const pct = ((fast / total) * 100).toFixed(1);

  return (
    <Card title="Request Latency" subtitle={`${pct}% of requests under 250ms`}>
      <div className="h-52 w-full">
        <ResponsiveContainer>
          <BarChart data={riskAnalytics.latency}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="bucket" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="count" radius={[6, 6, 0, 0]}>
              {riskAnalytics.latency.map((_, i) => <Cell key={i} fill={color(i)} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
