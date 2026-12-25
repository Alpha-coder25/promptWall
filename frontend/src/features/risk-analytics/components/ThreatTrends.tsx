import { LineChart, Line, XAxis, YAxis, Tooltip, Legend, CartesianGrid, ResponsiveContainer } from 'recharts';
import Card from '@/components/ui/Card';
import type { TrendPoint } from '@/types/risk-analytics';

export default function ThreatTrends({ data }: { data: TrendPoint[] }) {
  return (
    <Card title="Activity Trends" subtitle="Last 14 days (UTC) - real requests and decisions">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <LineChart data={data}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => v.slice(5)} />
            <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" isAnimationActive={false} dataKey="requests" stroke="#06b6d4" strokeWidth={2} dot={false} name="Requests" />
            <Line type="monotone" isAnimationActive={false} dataKey="threats" stroke="#ef4444" strokeWidth={2} dot={false} name="Threats" />
            <Line type="monotone" isAnimationActive={false} dataKey="blocked" stroke="#f59e0b" strokeWidth={2} dot={false} name="Blocked" />
            <Line type="monotone" isAnimationActive={false} dataKey="violations" stroke="#8b5cf6" strokeWidth={2} dot={false} name="Violations" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
