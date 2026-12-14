import { useState } from 'react';
import { Webhook, Loader2, CheckCircle2, XCircle, Clock } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { TestConnectionResult, WebhookIntegration } from '@/types/integrations';
import { connectionTheme } from '../lib/theme';
import { simulateTestConnection } from '@/services/mock/integrations';

export default function Webhooks({ items }: { items: WebhookIntegration[] }) {
  const [results, setResults] = useState<Record<string, TestConnectionResult | 'running'>>({});

  const test = async (id: string) => {
    setResults((prev) => ({ ...prev, [id]: 'running' }));
    const r = await simulateTestConnection(id);
    setResults((prev) => ({ ...prev, [id]: r }));
  };

  return (
    <Card title="Webhooks" subtitle={`${items.length} subscribed`}>
      <ul className="space-y-2">
        {items.map((w) => {
          const r = results[w.id];
          const okRate = Math.round(w.successRate * 100);
          return (
            <li key={w.id} className="rounded-lg border border-[hsl(var(--border))] p-3 text-[11px]">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Webhook size={13} className="text-sky-400" />
                  <p className="text-sm font-medium">{w.name}</p>
                </div>
                <span className={`rounded border px-1.5 py-0.5 text-[10px] uppercase ${connectionTheme[w.status]}`}>{w.status}</span>
              </div>
              <p className="mt-1 truncate font-mono text-[11px] text-slate-400">{w.url}</p>
              <div className="mt-1 flex flex-wrap gap-1">
                {w.events.map((e) => (
                  <span key={e} className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">{e}</span>
                ))}
              </div>
              <div className="mt-1 flex items-center gap-3 text-slate-500">
                <code className="font-mono text-[10px]">{w.secretMasked}</code>
                <span className={okRate >= 99 ? 'text-emerald-400' : okRate >= 95 ? 'text-yellow-400' : 'text-red-400'}>
                  {okRate}% delivery
                </span>
                {w.lastDeliveryAt && (
                  <span className="inline-flex items-center gap-1"><Clock size={10} /> {new Date(w.lastDeliveryAt).toLocaleTimeString()}</span>
                )}
              </div>
              <div className="mt-2 flex items-center gap-2">
                <button
                  onClick={() => test(w.id)}
                  disabled={r === 'running'}
                  className="inline-flex items-center gap-1 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-2 py-1 text-[11px] text-cyan-400 hover:bg-cyan-500/20 disabled:opacity-50"
                >
                  {r === 'running' ? <Loader2 size={11} className="animate-spin" /> : 'Test connection'}
                </button>
                {r && r !== 'running' && (
                  <span className={`inline-flex items-center gap-1 ${r.ok ? 'text-emerald-400' : 'text-red-400'}`}>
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
