import { useState } from 'react';
import { Search, ToggleLeft, ToggleRight } from 'lucide-react';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { signals as seed } from '@/services/mock/threat-detection';
import type { DetectionSignal } from '@/types/threat-detection';

export default function DetectionSignalLibrary() {
  const [query, setQuery] = useState('');
  const [list, setList] = useState<DetectionSignal[]>(seed);

  const toggle = (id: string) =>
    setList((prev) => prev.map((s) => (s.id === id ? { ...s, enabled: !s.enabled } : s)));

  const filtered = list.filter(
    (s) =>
      s.name.toLowerCase().includes(query.toLowerCase()) ||
      s.category.toLowerCase().includes(query.toLowerCase()),
  );

  return (
    <Card
      title="Detection Signal Library"
      subtitle={`${list.length} signals · ${list.filter((s) => s.enabled).length} enabled`}
    >
      <div className="mb-3 flex items-center gap-2 rounded-lg bg-[hsl(var(--surface-2))] px-3 py-1.5">
        <Search size={14} className="text-slate-500" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search signals..."
          className="w-full bg-transparent text-sm placeholder:text-slate-500 focus:outline-none"
        />
      </div>
      <ul className="max-h-80 space-y-2 overflow-y-auto pr-1">
        {filtered.map((s) => (
          <li key={s.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-sm font-medium">{s.name}</p>
                  <Badge tone={s.severity}>{s.severity}</Badge>
                  <span className="text-[11px] text-slate-500">{s.category}</span>
                </div>
                <p className="mt-1 text-xs text-slate-400">{s.description}</p>
                <code className="mt-1.5 inline-block max-w-full truncate rounded bg-black/40 px-2 py-0.5 text-[11px] text-cyan-300">{s.pattern}</code>
              </div>
              <div className="flex shrink-0 flex-col items-end gap-1">
                <button onClick={() => toggle(s.id)} className={s.enabled ? 'text-cyan-400' : 'text-slate-600'}>
                  {s.enabled ? <ToggleRight size={24} /> : <ToggleLeft size={24} />}
                </button>
                <span className="text-[11px] tabular-nums text-slate-500">{s.detections24h}/24h</span>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}