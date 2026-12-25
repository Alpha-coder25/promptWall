import { LineChart, Line, XAxis, YAxis, Tooltip, Legend, CartesianGrid, ResponsiveContainer } from 'recharts';
import Card from '@/components/ui/Card';
import type { DetectionVolumePoint } from '@/types/risk-analytics';

export default function DetectionPerformance({ data }: { data: DetectionVolumePoint[] }) {
  return (
    <Card title="Detection Volume" subtitle="Detections, flagged requests and blocks per day">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <LineChart data={data}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => v.slice(5)} />
            <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" isAnimationActive={false} dataKey="detections" stroke="#22c55e" strokeWidth={2} dot={false} name="Detections" />
            <Line type="monotone" isAnimationActive={false} dataKey="flagged_requests" stroke="#06b6d4" strokeWidth={2} dot={false} name="Flagged requests" />
            <Line type="monotone" isAnimationActive={false} dataKey="blocked" stroke="#f59e0b" strokeWidth={2} dot={false} name="Blocked" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
