import { Globe, Shield } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { OpenAIEndpoint } from '@/types/integrations';
import { connectionTheme } from '../lib/theme';

export default function OpenAIEndpoints({ endpoints }: { endpoints: OpenAIEndpoint[] }) {
  return (
    <Card title="OpenAI-compatible Endpoint" subtitle={`${endpoints.length} endpoint(s) exposed`}>
      <ul className="space-y-1.5">
        {endpoints.map((e) => (
          <li key={e.id} className="rounded-md border border-[hsl(var(--border))] p-2.5 text-[11px]">
            <div className="flex items-center justify-between gap-2">
              <div className="flex min-w-0 items-center gap-2">
                <Globe size={12} className="shrink-0 text-cyan-400" />
                <p className="truncate text-sm text-slate-200">{e.name}</p>
                <span className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">{e.version}</span>
              </div>
              <span className={`shrink-0 rounded border px-1.5 py-0.5 text-[10px] uppercase ${connectionTheme[e.status]}`}>
                {e.status}
              </span>
            </div>
            <p className="mt-1 font-mono text-[11px] text-cyan-300">{e.path}</p>
            <div className="mt-1 flex items-center gap-3 text-slate-500">
              <span className="flex items-center gap-1"><Shield size={10} /> {e.authMethod}</span>
              <span>{e.requestCount24h.toLocaleString()} req/24h</span>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
