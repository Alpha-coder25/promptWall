import { AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from 'recharts';
import Card from '@/components/ui/Card';
import { riskAnalytics } from '@/services/mock/risk-analytics';

export default function FalsePositiveRate() {
  const latest = riskAnalytics.falsePositiveRate[riskAnalytics.falsePositiveRate.length - 1].rate;
  return (
    <Card
      title="False-Positive Rate"
      subtitle={`Latest: ${(latest * 100).toFixed(2)}%`}
    >
      <div className="h-52 w-full">
        <ResponsiveContainer>
          <AreaChart data={riskAnalytics.falsePositiveRate}>
            <defs>
              <linearGradient id="fp" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#f59e0b" stopOpacity={0.5} />
                <stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => v.slice(5)} />
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={(v) => `${(v * 100).toFixed(1)}%`} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} formatter={(v) => `${(Number(v) * 100).toFixed(2)}%`} />
            <Area type="monotone" dataKey="rate" stroke="#f59e0b" fill="url(#fp)" name="FP rate" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
