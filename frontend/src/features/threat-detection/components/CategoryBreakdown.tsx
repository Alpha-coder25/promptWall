import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from 'recharts';
import Card from '@/components/ui/Card';
import { categoryBreakdown } from '@/services/mock/threat-detection';

export default function CategoryBreakdown() {
  return (
    <Card title="Threat Category Breakdown" subtitle="Detections by category (last 24h)">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <BarChart data={categoryBreakdown} layout="vertical" margin={{ left: 40 }}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey="category" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} width={130} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="count" radius={[0, 6, 6, 0]}>
              {categoryBreakdown.map((c) => <Cell key={c.category} fill={c.color} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <ul className="mt-3 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
        {categoryBreakdown.map((c) => (
          <li key={c.category} className="flex items-center justify-between text-xs">
            <span className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full" style={{ background: c.color }} />
              {c.category}
            </span>
            <span className={`tabular-nums ${c.deltaPct < 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              {c.deltaPct > 0 ? '+' : ''}{c.deltaPct}%
            </span>
          </li>
        ))}
      </ul>
    </Card>
  );
}