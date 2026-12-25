import { AppWindow, Clock, User } from 'lucide-react';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import type { Application } from '@/types/applications';
import { envClass, healthTheme } from '../lib/theme';

const decisionTone: Record<string, 'emerald' | 'amber' | 'red' | 'slate'> = {
  allow: 'emerald',
  deny: 'red',
  needs_approval: 'amber',
  error: 'red',
};

export default function ApplicationIdentity({ app }: { app: Application }) {
  return (
    <Card
      title={app.name}
      subtitle={`Owner: ${app.owner}`}
      action={
        <div className="flex items-center gap-2">
          <span className={`rounded border px-2 py-0.5 text-[10px] uppercase ${envClass(app.environment)}`}>
            {app.environment}
          </span>
          <span className={`rounded border px-2 py-0.5 text-[10px] uppercase ${healthTheme[app.health]}`}>
            {app.status}
          </span>
        </div>
      }
    >
      <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
        <div className="flex items-start gap-2">
          <AppWindow size={12} className="mt-0.5 text-cyan-400" />
          <div className="min-w-0">
            <p className="text-slate-500">Agent ID</p>
            <p className="break-all font-mono text-[11px] text-cyan-300">{app.id}</p>
          </div>
        </div>
        <div className="flex items-start gap-2">
          <User size={12} className="mt-0.5 text-cyan-400" />
          <div className="min-w-0">
            <p className="text-slate-500">Status</p>
            <p className="text-slate-300">{app.status}</p>
          </div>
        </div>
        <div className="flex items-start gap-2">
          <Clock size={12} className="mt-0.5 text-cyan-400" />
          <div>
            <p className="text-slate-500">Created</p>
            <p className="text-slate-300">{new Date(app.created_at).toLocaleString()}</p>
          </div>
        </div>
        <div className="flex items-start gap-2">
          <Clock size={12} className="mt-0.5 text-cyan-400" />
          <div>
            <p className="text-slate-500">Last tool call</p>
            <p className="text-slate-300">
              {app.last_activity ? new Date(app.last_activity).toLocaleString() : 'No tool calls'}
            </p>
          </div>
        </div>
      </div>

      <div className="mt-4">
        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))]">
          Recent Tool Decisions
        </p>
        {app.recent_decisions.length === 0 ? (
          <p className="text-xs text-[hsl(var(--muted))]">No tool calls recorded for this agent.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[11px] uppercase tracking-wider text-[hsl(var(--muted))]">
                <tr className="border-b border-[hsl(var(--border))]">
                  <th className="py-2">Time</th>
                  <th className="py-2">Tool</th>
                  <th className="py-2">Decision</th>
                  <th className="py-2">Reason</th>
                </tr>
              </thead>
              <tbody>
                {app.recent_decisions.map((d) => (
                  <tr key={d.id} className="border-b border-[hsl(var(--border))]/60">
                    <td className="py-2 text-slate-500">{new Date(d.created_at).toLocaleString()}</td>
                    <td className="py-2 font-mono text-cyan-300">{d.tool_name}</td>
                    <td className="py-2">
                      <Badge tone={decisionTone[d.decision] || 'slate'}>{d.decision}</Badge>
                    </td>
                    <td className="max-w-[320px] py-2 text-slate-400">{d.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Card>
  );
}
