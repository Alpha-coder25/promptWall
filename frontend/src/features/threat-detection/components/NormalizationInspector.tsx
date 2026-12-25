import { useState } from 'react';
import { ArrowRight, GitBranch } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { NormalizationStage } from '@/types/threat-detection';

interface Props {
  requestId: string | null;
  stages: NormalizationStage[];
}

export default function NormalizationInspector({ requestId, stages }: Props) {
  const [active, setActive] = useState(0);
  const current = stages[Math.min(active, Math.max(stages.length - 1, 0))];

  return (
    <Card
      title="Normalization Inspector"
      subtitle={
        requestId
          ? `Latest request ${requestId.slice(0, 8)} - flags, hashes and decision`
          : 'Latest request - flags, hashes and decision'
      }
    >
      {stages.length === 0 || !current ? (
        <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">
          No request data recorded.
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[240px_1fr]">
          <ol className="space-y-1">
            {stages.map((s, i) => (
              <li key={s.step}>
                <button
                  onClick={() => setActive(i)}
                  className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs transition-colors ${
                    i === active ? 'bg-cyan-500/10 text-cyan-400' : 'text-slate-400 hover:bg-white/5'
                  }`}
                >
                  <span className={`flex h-5 w-5 items-center justify-center rounded-full text-[10px] ${i === active ? 'bg-cyan-500 text-slate-950' : 'bg-white/5'}`}>
                    {s.step}
                  </span>
                  <span className="truncate">{s.stage}</span>
                  {s.changed && <GitBranch size={12} className="shrink-0 text-yellow-400" />}
                </button>
              </li>
            ))}
          </ol>

          <div className="rounded-lg border border-[hsl(var(--border))] bg-black/30 p-3">
            <div className="mb-2 flex items-center gap-2 text-xs text-slate-400">
              <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-cyan-400">Step {current.step}</span>
              <span>{current.stage}</span>
              {current.changed && <span className="text-yellow-400">flagged</span>}
            </div>
            <pre className="overflow-x-auto whitespace-pre-wrap break-all rounded bg-black/50 p-3 font-mono text-[12px] leading-relaxed text-slate-200">
              {current.value}
            </pre>
            {current.notes && (
              <p className="mt-2 flex items-center gap-1.5 text-[11px] text-slate-500">
                <ArrowRight size={12} /> {current.notes}
              </p>
            )}
            <div className="mt-3 flex gap-1">
              {stages.map((_, i) => (
                <span key={i} className={`h-1 flex-1 rounded ${i <= active ? 'bg-cyan-500' : 'bg-white/10'}`} />
              ))}
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}
