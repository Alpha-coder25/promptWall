import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from 'recharts';
import Card from '@/components/ui/Card';
import type { ThreatCategoryStat } from '@/types/threat-detection';

export default function CategoryBreakdown({ data }: { data: ThreatCategoryStat[] }) {
  return (
    <Card title="Threat Category Breakdown" subtitle="Detections by category">
      {data.length === 0 ? (
        <p className="flex h-64 items-center justify-center text-sm text-[hsl(var(--muted))]">
          No detections recorded.
        </p>
      ) : (
        <>
          <div className="h-64 w-full">
            <ResponsiveContainer>
              <BarChart data={data} layout="vertical" margin={{ left: 40 }}>
                <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="category" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} width={130} />
                <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="count" isAnimationActive={false} radius={[0, 6, 6, 0]}>
                  {data.map((c) => <Cell key={c.category} fill={c.color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ul className="mt-3 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            {data.map((c) => (
              <li key={c.category} className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full" style={{ background: c.color }} />
                  {c.category}
                </span>
                <span className="tabular-nums text-slate-300">{c.count}</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </Card>
  );
}
