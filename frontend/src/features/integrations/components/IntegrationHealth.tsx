import Card from '@/components/ui/Card';
import { connectionTheme, healthTheme } from '../lib/theme';
import type { IntegrationsBundle } from '@/types/integrations';

export default function IntegrationHealth({ data }: { data: IntegrationsBundle }) {
  const rows: { id: string; name: string; kind: string; status: string; health?: string }[] = [
    ...data.openaiEndpoints.map((e) => ({ id: e.id, name: e.name, kind: 'endpoint', status: e.status })),
    ...data.llmProviders.map((p) => ({ id: p.id, name: `${p.provider} · ${p.model}`, kind: 'llm', status: p.status, health: p.health })),
    ...data.mcp.map((m) => ({ id: m.id, name: m.name, kind: 'mcp', status: m.status, health: m.health })),
    ...data.webhooks.map((w) => ({ id: w.id, name: w.name, kind: 'webhook', status: w.status })),
  ];

  const connected = rows.filter((r) => r.status === 'connected').length;
  const errored = rows.filter((r) => r.status === 'error').length;

  return (
    <Card
      title="Integration Health"
      subtitle={`${connected}/${rows.length} connected · ${errored} error`}
    >
      <ul className="space-y-1">
        {rows.map((r) => (
          <li key={r.id} className="flex items-center justify-between gap-2 rounded border border-[hsl(var(--border))] px-2 py-1.5 text-[11px]">
            <div className="flex min-w-0 items-center gap-2">
              <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">{r.kind}</span>
              <span className="truncate text-slate-200">{r.name}</span>
            </div>
            <div className="flex items-center gap-2">
              {r.health && <span className={`${healthTheme[r.health as keyof typeof healthTheme]}`}>●</span>}
              <span className={`rounded border px-1.5 py-0.5 text-[10px] uppercase ${connectionTheme[r.status as keyof typeof connectionTheme]}`}>{r.status}</span>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
