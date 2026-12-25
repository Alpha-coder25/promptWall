import { useState } from 'react';
import { Search, AppWindow, Circle } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { Application } from '@/types/applications';
import { envClass, healthTheme } from '../lib/theme';

interface Props {
  applications: Application[];
  activeId?: string;
  onSelect: (id: string) => void;
}

export default function ApplicationList({ applications, activeId, onSelect }: Props) {
  const [q, setQ] = useState('');
  const query = q.toLowerCase();
  const filtered = applications.filter(
    (a) =>
      a.name.toLowerCase().includes(query) ||
      a.environment.toLowerCase().includes(query) ||
      a.owner.toLowerCase().includes(query),
  );

  return (
    <Card title="Registered Agents" subtitle={`${applications.length} agents`}>
      <div className="mb-3 flex items-center gap-2 rounded-lg bg-[hsl(var(--surface-2))] px-3 py-1.5">
        <Search size={14} className="text-slate-500" />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search agents..."
          className="w-full bg-transparent text-sm placeholder:text-slate-500 focus:outline-none"
        />
      </div>
      {filtered.length === 0 ? (
        <p className="py-4 text-center text-xs text-[hsl(var(--muted))]">No matching agents.</p>
      ) : (
        <ul className="space-y-1.5">
          {filtered.map((a) => {
            const active = a.id === activeId;
            return (
              <li key={a.id}>
                <button
                  onClick={() => onSelect(a.id)}
                  className={`w-full rounded-lg border px-3 py-2.5 text-left transition-colors ${
                    active ? 'border-cyan-500/40 bg-cyan-500/10' : 'border-[hsl(var(--border))] hover:bg-white/5'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-2">
                      <AppWindow size={13} className="shrink-0 text-cyan-400" />
                      <p className="truncate text-sm font-medium">{a.name}</p>
                    </div>
                    <Circle
                      size={9}
                      fill="currentColor"
                      className={
                        a.health === 'healthy' ? 'text-emerald-400'
                        : a.health === 'degraded' ? 'text-yellow-400'
                        : 'text-red-400'
                      }
                    />
                  </div>
                  <div className="mt-1 flex items-center gap-1.5 text-[11px]">
                    <span className={`rounded border px-1.5 py-0.5 ${envClass(a.environment)}`}>{a.environment}</span>
                    <span className={`rounded border px-1.5 py-0.5 ${healthTheme[a.health]}`}>{a.status}</span>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}
