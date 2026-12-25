import { AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, Legend } from 'recharts';
import Card from '@/components/ui/Card';
import type { ActivityPoint } from '@/types/applications';

export default function RequestActivity({ data }: { data: ActivityPoint[] }) {
  const total = data.reduce((a, d) => a + d.calls, 0);
  const denied = data.reduce((a, d) => a + d.denied, 0);
  return (
    <Card title="Tool Activity" subtitle={`${total} tool calls · ${denied} denied (14d)`}>
      <div className="h-56 w-full">
        <ResponsiveContainer>
          <AreaChart data={data}>
            <defs>
              <linearGradient id="req" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#06b6d4" stopOpacity={0.4} />
                <stop offset="100%" stopColor="#06b6d4" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="blk" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ef4444" stopOpacity={0.4} />
                <stop offset="100%" stopColor="#ef4444" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => v.slice(5)} />
            <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Area type="monotone" isAnimationActive={false} dataKey="calls" stroke="#06b6d4" fill="url(#req)" name="Tool calls" />
            <Area type="monotone" isAnimationActive={false} dataKey="denied" stroke="#ef4444" fill="url(#blk)" name="Denied" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
