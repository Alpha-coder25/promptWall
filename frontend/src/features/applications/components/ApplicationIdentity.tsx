import { AppWindow, Fingerprint, Globe, Clock } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { Application } from '@/types/applications';
import { envTheme, healthTheme } from '../lib/theme';

export default function ApplicationIdentity({ app }: { app: Application }) {
  return (
    <Card
      title={app.name}
      subtitle={app.description}
      action={
        <div className="flex items-center gap-2">
          <span className={`rounded border px-2 py-0.5 text-[10px] uppercase ${envTheme[app.environment]}`}>{app.environment}</span>
          <span className={`rounded border px-2 py-0.5 text-[10px] uppercase ${healthTheme[app.health]}`}>{app.health}</span>
        </div>
      }
    >
      <div className="space-y-3 text-xs">
        <div className="flex items-start gap-2">
          <AppWindow size={12} className="mt-0.5 text-cyan-400" />
          <div className="min-w-0">
            <p className="text-slate-500">Application ID</p>
            <p className="font-mono text-[11px] text-cyan-300">{app.id}</p>
          </div>
        </div>
        <div className="flex items-start gap-2">
          <Globe size={12} className="mt-0.5 text-cyan-400" />
          <div className="min-w-0">
            <p className="text-slate-500">API Endpoint</p>
            <p className="break-all font-mono text-[11px] text-slate-300">{app.apiEndpoint}</p>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div className="flex items-start gap-2">
            <Clock size={12} className="mt-0.5 text-cyan-400" />
            <div>
              <p className="text-slate-500">Created</p>
              <p className="text-slate-300">{new Date(app.createdAt).toLocaleDateString()}</p>
            </div>
          </div>
          <div className="flex items-start gap-2">
            <Clock size={12} className="mt-0.5 text-cyan-400" />
            <div>
              <p className="text-slate-500">Last seen</p>
              <p className="text-slate-300">{new Date(app.lastSeenAt).toLocaleTimeString()}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Agents */}
      <div className="mt-4">
        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))]">
          Agent Identity
        </p>
        <ul className="space-y-1.5">
          {app.agents.map((ag) => (
            <li key={ag.id} className="rounded-md border border-[hsl(var(--border))] p-2 text-[11px]">
              <div className="flex items-center justify-between">
                <span className="font-medium text-slate-200">{ag.name}</span>
                <span className="text-slate-500">{ag.role}</span>
              </div>
              <p className="mt-1 flex items-center gap-1 truncate font-mono text-[10px] text-slate-400">
                <Fingerprint size={10} className="shrink-0 text-cyan-400" />
                {ag.identityIssuer}
              </p>
              <p className="truncate font-mono text-[10px] text-slate-500">{ag.identityHash}</p>
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}
