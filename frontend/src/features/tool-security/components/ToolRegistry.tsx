import { useState } from 'react';
import { Search, Wrench } from 'lucide-react';
import Card from '@/components/ui/Card';
import { tools } from '@/services/mock/tool-security';
import { riskTheme, authTheme } from '../lib/riskTheme';

interface Props {
  activeId?: string;
  onSelect: (id: string) => void;
}

export default function ToolRegistry({ activeId, onSelect }: Props) {
  const [q, setQ] = useState('');
  const filtered = tools.filter(
    (t) => t.name.toLowerCase().includes(q.toLowerCase()) || t.category.includes(q.toLowerCase()),
  );

  return (
    <Card title="Tool Registry" subtitle={`${tools.length} tools registered`}>
      <div className="mb-3 flex items-center gap-2 rounded-lg bg-[hsl(var(--surface-2))] px-3 py-1.5">
        <Search size={14} className="text-slate-500" />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search tools..."
          className="w-full bg-transparent text-sm placeholder:text-slate-500 focus:outline-none"
        />
      </div>
      <ul className="space-y-1.5">
        {filtered.map((t) => {
          const active = t.id === activeId;
          const r = riskTheme[t.riskLevel];
          const a = authTheme[t.authorization];
          return (
            <li key={t.id}>
              <button
                onClick={() => onSelect(t.id)}
                className={`w-full rounded-lg border px-3 py-2 text-left transition-colors ${
                  active ? 'border-cyan-500/40 bg-cyan-500/10' : 'border-[hsl(var(--border))] hover:bg-white/5'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2">
                    <Wrench size={13} className="shrink-0 text-sky-400" />
                    <p className="truncate font-mono text-xs text-sky-300">{t.name}</p>
                  </div>
                  <span className={`shrink-0 rounded border px-1.5 py-0.5 text-[10px] uppercase ${r.bg} ${r.text} ${r.border}`}>
                    {t.riskLevel}
                  </span>
                </div>
                <div className="mt-1 flex items-center gap-2 text-[11px]">
                  <span className={`rounded px-1.5 py-0.5 ${a.bg} ${a.text}`}>{t.authorization}</span>
                  <span className="text-slate-500">{t.category}</span>
                </div>
              </button>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
