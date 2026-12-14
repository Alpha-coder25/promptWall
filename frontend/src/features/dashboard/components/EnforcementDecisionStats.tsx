import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell, CartesianGrid } from 'recharts';
import Card from '@/components/ui/Card';
import { enforcement } from '@/services/mock/dashboard';

export default function EnforcementDecisionStats() {
  return (
    <Card title="Enforcement Decision Statistics" subtitle="Allow / Block / Redact / Escalate / Review">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <BarChart data={enforcement} layout="vertical" margin={{ left: 20 }}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey="decision" tick={{ fill: '#94a3b8', fontSize: 12 }} axisLine={false} tickLine={false} width={80} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="count" isAnimationActive={false} radius={[0, 6, 6, 0]}>
              {enforcement.map((e) => <Cell key={e.decision} fill={e.color} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}