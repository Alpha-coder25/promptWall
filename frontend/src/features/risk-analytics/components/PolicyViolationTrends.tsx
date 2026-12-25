import { AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from 'recharts';
import Card from '@/components/ui/Card';
import type { TrendPoint } from '@/types/risk-analytics';

export default function PolicyViolationTrends({ data }: { data: TrendPoint[] }) {
  return (
    <Card title="Policy Violation Trends" subtitle="Daily blocked requests plus denied tool calls">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <AreaChart data={data}>
            <defs>
              <linearGradient id="vio" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#8b5cf6" stopOpacity={0.5} />
                <stop offset="100%" stopColor="#8b5cf6" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => v.slice(5)} />
            <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Area type="monotone" isAnimationActive={false} dataKey="violations" stroke="#8b5cf6" fill="url(#vio)" name="Violations" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
