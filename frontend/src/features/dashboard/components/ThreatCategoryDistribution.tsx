import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import Card from '@/components/ui/Card';
import { categories } from '@/services/mock/dashboard';

export default function ThreatCategoryDistribution() {
  return (
    <Card title="Threat Category Distribution" subtitle="Grouped by attack vector">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <PieChart>
            <Pie isAnimationActive={false} data={categories} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
              {categories.map((c) => <Cell key={c.name} fill={c.color} />)}
            </Pie>
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}