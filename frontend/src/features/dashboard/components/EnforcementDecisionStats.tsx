import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell, CartesianGrid } from 'recharts';
import Card from '@/components/ui/Card';
import type { EnforcementStat } from '@/types/dashboard';

const color: Record<string, string> = {
  Allow: '#22c55e',
  Sanitize: '#f59e0b',
  Block: '#ef4444',
};

export default function EnforcementDecisionStats({ data }: { data: EnforcementStat[] }) {
  return (
    <Card title="Enforcement Decision Statistics" subtitle="Request decisions: allow / sanitize / block">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ left: 20 }}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey="decision" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} width={70} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="count" isAnimationActive={false} radius={[0, 6, 6, 0]}>
              {data.map((d) => <Cell key={d.decision} fill={color[d.decision] ?? '#64748b'} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
