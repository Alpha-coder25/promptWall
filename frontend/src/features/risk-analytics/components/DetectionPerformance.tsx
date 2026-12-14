import { LineChart, Line, XAxis, YAxis, Tooltip, Legend, CartesianGrid, ResponsiveContainer } from 'recharts';
import Card from '@/components/ui/Card';
import { riskAnalytics } from '@/services/mock/risk-analytics';

export default function DetectionPerformance() {
  return (
    <Card title="Detection Performance" subtitle="Precision / Recall / F1 (14 days)">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <LineChart data={riskAnalytics.detectionPerf}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => v.slice(5)} />
            <YAxis domain={[0.7, 1]} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} formatter={(v) => `${(Number(v) * 100).toFixed(1)}%`} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" dataKey="precision" stroke="#22c55e" strokeWidth={2} dot={false} name="Precision" />
            <Line type="monotone" dataKey="recall" stroke="#06b6d4" strokeWidth={2} dot={false} name="Recall" />
            <Line type="monotone" dataKey="f1" stroke="#f59e0b" strokeWidth={2} dot={false} name="F1" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
