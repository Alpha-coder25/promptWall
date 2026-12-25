import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from 'recharts';
import Card from '@/components/ui/Card';
import type { RiskBucket } from '@/types/dashboard';

const color = (i: number) => ['#22c55e', '#84cc16', '#facc15', '#f97316', '#ef4444'][i] ?? '#64748b';

export default function RiskScoreDistribution({ data }: { data: RiskBucket[] }) {
  return (
    <Card title="Risk Score Distribution" subtitle="Request risk buckets (score 0-100)">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <BarChart data={data}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="bucket" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="count" isAnimationActive={false} radius={[6, 6, 0, 0]}>
              {data.map((_, i) => <Cell key={i} fill={color(i)} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
