import { useState } from 'react';
import { Cpu, Key, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { LLMProvider, TestConnectionResult } from '@/types/integrations';
import { connectionTheme, healthTheme, providerLabel } from '../lib/theme';
import { simulateTestConnection } from '@/services/mock/integrations';

interface Props {
  providers: LLMProvider[];
}

export default function LLMProviders({ providers }: Props) {
  const [results, setResults] = useState<Record<string, TestConnectionResult | 'running'>>({});

  const test = async (id: string) => {
    setResults((prev) => ({ ...prev, [id]: 'running' }));
    const r = await simulateTestConnection(id);
    setResults((prev) => ({ ...prev, [id]: r }));
  };

  return (
    <Card title="LLM Provider Configuration" subtitle={`${providers.length} providers configured`}>
      <ul className="space-y-2">
        {providers.map((p) => {
          const r = results[p.id];
          return (
            <li key={p.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Cpu size={14} className="text-cyan-400" />
                  <p className="text-sm font-medium">{providerLabel[p.provider]}</p>
                  <span className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">{p.model}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-[11px] ${healthTheme[p.health]}`}>● {p.health}</span>
                  <span className={`rounded border px-1.5 py-0.5 text-[10px] uppercase ${connectionTheme[p.status]}`}>
                    {p.status}
                  </span>
                </div>
              </div>
              <p className="mt-1 font-mono text-[11px] text-slate-400">{p.baseUrl}</p>

              {/* Credentials */}
              <div className="mt-2">
                <p className="mb-1 flex items-center gap-1 text-[10px] uppercase tracking-wider text-slate-500">
                  <Key size={10} /> API credentials
                </p>
                <ul className="space-y-1">
                  {p.credentials.map((c) => (
                    <li key={c.id} className="flex items-center justify-between rounded border border-[hsl(var(--border))] bg-black/30 px-2 py-1 text-[11px]">
                      <div className="min-w-0">
                        <span className="text-slate-300">{c.label}</span>
                        <code className="ml-2 font-mono text-[10px] text-slate-500">{c.maskedValue}</code>
                      </div>
                      <span className="shrink-0 text-[10px] text-slate-500">
                        {c.expiresAt ? `exp ${new Date(c.expiresAt).toLocaleDateString()}` : 'no expiry'}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Test connection */}
              <div className="mt-2 flex items-center gap-2">
                <button
                  onClick={() => test(p.id)}
                  disabled={r === 'running'}
                  className="inline-flex items-center gap-1 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-2 py-1 text-[11px] text-cyan-400 hover:bg-cyan-500/20 disabled:opacity-50"
                >
                  {r === 'running' ? <Loader2 size={11} className="animate-spin" /> : 'Test connection'}
                </button>
                {r && r !== 'running' && (
                  <span className={`inline-flex items-center gap-1 text-[11px] ${r.ok ? 'text-emerald-400' : 'text-red-400'}`}>
                    {r.ok ? <CheckCircle2 size={11} /> : <XCircle size={11} />} {r.message} · {r.latencyMs}ms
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
