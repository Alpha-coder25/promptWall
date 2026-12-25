import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from 'recharts';
import Card from '@/components/ui/Card';
import type { TimelinePoint } from '@/types/dashboard';

export default function SecurityActivityTimeline({ data }: { data: TimelinePoint[] }) {
  return (
    <Card title="Security Activity Timeline" subtitle="Last 24 hours (UTC) - real requests from this project">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <AreaChart data={data}>
            <defs>
              <linearGradient id="req" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#06b6d4" stopOpacity={0.4} />
                <stop offset="100%" stopColor="#06b6d4" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="thr" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ef4444" stopOpacity={0.4} />
                <stop offset="100%" stopColor="#ef4444" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} interval={3} />
            <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Area type="monotone" isAnimationActive={false} dataKey="requests" stroke="#06b6d4" fill="url(#req)" name="Requests" />
            <Area type="monotone" isAnimationActive={false} dataKey="threats" stroke="#ef4444" fill="url(#thr)" name="Threats" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
