import { useState } from 'react';
import { Plug, Loader2, CheckCircle2, XCircle } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { MCPIntegration, TestConnectionResult } from '@/types/integrations';
import { connectionTheme, healthTheme } from '../lib/theme';
import { simulateTestConnection } from '@/services/mock/integrations';

export default function MCPIntegrations({ items }: { items: MCPIntegration[] }) {
  const [results, setResults] = useState<Record<string, TestConnectionResult | 'running'>>({});

  const test = async (id: string) => {
    setResults((prev) => ({ ...prev, [id]: 'running' }));
    const r = await simulateTestConnection(id);
    setResults((prev) => ({ ...prev, [id]: r }));
  };

  return (
    <Card title="MCP Integration" subtitle={`${items.length} MCP servers`}>
      <ul className="space-y-2">
        {items.map((m) => {
          const r = results[m.id];
          return (
            <li key={m.id} className="rounded-lg border border-[hsl(var(--border))] p-3 text-[11px]">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Plug size={13} className="text-purple-400" />
                  <p className="text-sm font-medium">{m.name}</p>
                  <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">{m.transport}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`${healthTheme[m.health]}`}>● {m.health}</span>
                  <span className={`rounded border px-1.5 py-0.5 text-[10px] uppercase ${connectionTheme[m.status]}`}>{m.status}</span>
                </div>
              </div>
              <p className="mt-1 truncate font-mono text-[11px] text-slate-400">{m.endpoint}</p>
              <p className="mt-1 text-slate-500">tools: {m.tools.join(', ')}</p>
              {m.lastHandshakeAt && (
                <p className="text-[10px] text-slate-500">last handshake {new Date(m.lastHandshakeAt).toLocaleTimeString()}</p>
              )}
              <div className="mt-2 flex items-center gap-2">
                <button
                  onClick={() => test(m.id)}
                  disabled={r === 'running'}
                  className="inline-flex items-center gap-1 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-2 py-1 text-[11px] text-cyan-400 hover:bg-cyan-500/20 disabled:opacity-50"
                >
                  {r === 'running' ? <Loader2 size={11} className="animate-spin" /> : 'Test connection'}
                </button>
                {r && r !== 'running' && (
                  <span className={`inline-flex items-center gap-1 ${r.ok ? 'text-emerald-400' : 'text-red-400'}`}>
                    {r.ok ? <CheckCircle2 size={11} /> : <XCircle size={11} />} {r.message}
                  </span>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
