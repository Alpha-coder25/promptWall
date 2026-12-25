import { useState } from 'react';
import { Search } from 'lucide-react';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import type { ObservedSignal } from '@/types/threat-detection';

export default function DetectionSignalLibrary({ signals }: { signals: ObservedSignal[] }) {
  const [query, setQuery] = useState('');
  const filtered = signals.filter(
    (s) =>
      s.name.toLowerCase().includes(query.toLowerCase()) ||
      s.category.toLowerCase().includes(query.toLowerCase()),
  );

  return (
    <Card
      title="Observed Signals"
      subtitle={`${signals.length} signals seen in recorded detections`}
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
      {filtered.length === 0 ? (
        <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">No observed signals.</p>
      ) : (
        <ul className="max-h-80 space-y-2 overflow-y-auto pr-1">
          {filtered.map((s) => (
            <li key={s.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-mono text-sm font-medium">{s.name}</p>
                    <Badge tone="slate">{s.layer}</Badge>
                    <span className="text-[11px] text-slate-500">{s.category}</span>
                  </div>
                  <p className="mt-1 text-[11px] text-slate-500">detector {s.detector_version}</p>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1">
                  <span className="text-sm font-semibold tabular-nums">{s.count}</span>
                  <span className="text-[11px] tabular-nums text-slate-500">
                    {s.last_seen ? new Date(s.last_seen).toLocaleTimeString() : '—'}
                  </span>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
