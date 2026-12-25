import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import Card from '@/components/ui/Card';
import type { CategorySlice } from '@/types/dashboard';

const palette = ['#ef4444', '#f59e0b', '#8b5cf6', '#06b6d4', '#22c55e', '#ec4899', '#64748b'];

export default function ThreatCategoryDistribution({ data }: { data: CategorySlice[] }) {
  return (
    <Card title="Threat Category Distribution" subtitle="Detected categories from real requests">
      {data.length === 0 ? (
        <p className="flex h-64 items-center justify-center text-sm text-[hsl(var(--muted))]">
          No detections recorded.
        </p>
      ) : (
        <div className="h-64 w-full">
          <ResponsiveContainer>
            <PieChart>
              <Pie isAnimationActive={false} data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                {data.map((c, i) => <Cell key={c.name} fill={palette[i % palette.length]} />)}
              </Pie>
              <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  );
}
