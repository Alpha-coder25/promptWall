import { Activity, ShieldAlert, Zap } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { Application } from '@/types/applications';

const stat = (label: string, value: string, tone: 'good' | 'warn' | 'bad' = 'good') => (
  <div className="rounded-md border border-[hsl(var(--border))] p-2.5">
    <p className="text-[10px] uppercase tracking-wider text-slate-500">{label}</p>
    <p className={`mt-1 text-lg font-semibold tabular-nums ${
      tone === 'good' ? 'text-emerald-400' : tone === 'warn' ? 'text-yellow-400' : 'text-red-400'
    }`}>{value}</p>
  </div>
);

export default function HealthStatusPanel({ app }: { app: Application }) {
  return (
    <Card title="Activity Summary" subtitle="Recorded tool-call activity">
      <div className="grid grid-cols-2 gap-2">
        {stat('Tool calls', String(app.total_calls), app.total_calls > 0 ? 'good' : 'warn')}
        {stat('Denied', String(app.denied), app.denied === 0 ? 'good' : 'bad')}
      </div>
      <ul className="mt-3 space-y-1 text-[11px] text-slate-400">
        <li className="flex items-center gap-1.5">
          <Activity size={11} className="text-cyan-400" />
          Last call {app.last_activity ? new Date(app.last_activity).toLocaleTimeString() : 'none'}
        </li>
        <li className="flex items-center gap-1.5">
          <Zap size={11} className="text-cyan-400" /> Env: {app.environment}
        </li>
        {app.denied > 0 && (
          <li className="flex items-center gap-1.5 text-red-400">
            <ShieldAlert size={11} /> Denied tool calls recorded
          </li>
        )}
      </ul>
    </Card>
  );
}
