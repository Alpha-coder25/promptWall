import { AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, Legend } from 'recharts';
import Card from '@/components/ui/Card';
import type { RequestActivityPoint } from '@/types/applications';

export default function RequestActivity({ data }: { data: RequestActivityPoint[] }) {
  const total = data.reduce((a, d) => a + d.requests, 0);
  const blocked = data.reduce((a, d) => a + d.blocked, 0);
  return (
    <Card title="Request Activity" subtitle={`${total.toLocaleString()} requests · ${blocked} blocked (14d)`}>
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
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Area type="monotone" dataKey="requests" stroke="#06b6d4" fill="url(#req)" name="Requests" />
            <Area type="monotone" dataKey="blocked" stroke="#ef4444" fill="url(#blk)" name="Blocked" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
