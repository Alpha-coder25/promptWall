import { Activity, Zap, AlertTriangle } from 'lucide-react';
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
    <Card title="Health Status" subtitle="Service health snapshot">
      <div className="grid grid-cols-3 gap-2">
        {stat('Uptime', `${app.uptimePct}%`, app.uptimePct >= 99 ? 'good' : app.uptimePct >= 95 ? 'warn' : 'bad')}
        {stat('Latency', app.latencyMs ? `${app.latencyMs}ms` : '—', app.latencyMs > 0 && app.latencyMs < 400 ? 'good' : app.latencyMs < 800 ? 'warn' : 'bad')}
        {stat('Error rate', `${app.errorRatePct}%`, app.errorRatePct < 1 ? 'good' : app.errorRatePct < 5 ? 'warn' : 'bad')}
      </div>
      <ul className="mt-3 space-y-1 text-[11px] text-slate-400">
        <li className="flex items-center gap-1.5"><Activity size={11} className="text-cyan-400" /> Last seen {new Date(app.lastSeenAt).toLocaleTimeString()}</li>
        <li className="flex items-center gap-1.5"><Zap size={11} className="text-cyan-400" /> Env: {app.environment}</li>
        {app.health !== 'healthy' && (
          <li className="flex items-center gap-1.5 text-yellow-400"><AlertTriangle size={11} /> Investigate degradation</li>
        )}
      </ul>
    </Card>
  );
}
