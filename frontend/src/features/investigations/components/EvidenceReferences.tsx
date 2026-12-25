import { useState } from 'react';
import { Download, Hash, FileText, Paperclip, Camera, ExternalLink, Search } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { StageEvidence, TimelineEvent } from '@/types/investigations';

interface EvidenceWithStage extends StageEvidence {
  stage: string;
  at: string;
}

const evidenceIcon = (type: StageEvidence['type']) => {
  switch (type) {
    case 'hash': return Hash;
    case 'attachment': return Paperclip;
    case 'external': return ExternalLink;
    case 'snapshot': return Camera;
    default: return FileText;
  }
};

export default function EvidenceReferences({ events }: { events: TimelineEvent[] }) {
  const [query, setQuery] = useState('');

  const all: EvidenceWithStage[] = events.flatMap((ev) =>
    (ev.evidence ?? []).map((e) => ({ ...e, stage: ev.stage, at: ev.at })),
  );

  const filtered = all.filter(
    (e) => e.label.toLowerCase().includes(query.toLowerCase()) ||
           e.ref.toLowerCase().includes(query.toLowerCase()),
  );

  return (
    <Card
      title="Evidence References"
      subtitle={`${all.length} items collected`}
      action={
        <button
          onClick={() => {
            const blob = new Blob([JSON.stringify(all, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `custos-evidence-${Date.now()}.json`;
            document.body.appendChild(link);
            link.click();
            link.remove();
            URL.revokeObjectURL(url);
          }}
          disabled={all.length === 0}
          className="inline-flex items-center gap-1 rounded-md border border-[hsl(var(--border))] px-2 py-1 text-[11px] text-slate-300 hover:bg-white/5 disabled:opacity-40"
        >
          <Download size={11} /> Export bundle
        </button>
      }
    >
      <div className="mb-2 flex items-center gap-2 rounded-lg bg-[hsl(var(--surface-2))] px-3 py-1.5">
        <Search size={13} className="text-slate-500" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search evidence..."
          className="w-full bg-transparent text-xs placeholder:text-slate-500 focus:outline-none"
        />
      </div>
      <ul className="space-y-1.5">
        {filtered.map((e) => {
          const Icon = evidenceIcon(e.type);
          return (
            <li key={e.id} className="rounded-md border border-[hsl(var(--border))] p-2 text-[11px]">
              <div className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-1.5">
                  <Icon size={12} className="shrink-0 text-cyan-400" />
                  <span className="truncate text-slate-200">{e.label}</span>
                </div>
                <span className="shrink-0 rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">{e.type}</span>
              </div>
              <code className="mt-1 block truncate font-mono text-[10px] text-cyan-300">{e.ref}</code>
              <p className="mt-0.5 text-[10px] text-slate-500">{e.stage} · {new Date(e.at).toLocaleTimeString()}</p>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
