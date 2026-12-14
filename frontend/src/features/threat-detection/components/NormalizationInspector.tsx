import { useState } from 'react';
import { ArrowRight, GitBranch } from 'lucide-react';
import Card from '@/components/ui/Card';
import { normalizationTrace } from '@/services/mock/threat-detection';

export default function NormalizationInspector() {
  const [active, setActive] = useState(normalizationTrace.length - 1);

  return (
    <Card title="Normalization Inspector" subtitle="Custos normalization pipeline — step by step">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[240px_1fr]">
        {/* Step list */}
        <ol className="space-y-1">
          {normalizationTrace.map((s, i) => (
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

        {/* Stage detail */}
        <div className="rounded-lg border border-[hsl(var(--border))] bg-black/30 p-3">
          <div className="mb-2 flex items-center gap-2 text-xs text-slate-400">
            <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-cyan-400">Stage {normalizationTrace[active].step}</span>
            <span>{normalizationTrace[active].stage}</span>
            {normalizationTrace[active].changed && <span className="text-yellow-400">modified</span>}
          </div>
          <pre className="overflow-x-auto whitespace-pre-wrap break-all rounded bg-black/50 p-3 font-mono text-[12px] leading-relaxed text-slate-200">
            {normalizationTrace[active].value}
          </pre>
          {normalizationTrace[active].notes && (
            <p className="mt-2 flex items-center gap-1.5 text-[11px] text-slate-500">
              <ArrowRight size={12} /> {normalizationTrace[active].notes}
            </p>
          )}
          <div className="mt-3 flex gap-1">
            {normalizationTrace.map((_, i) => (
              <span key={i} className={`h-1 flex-1 rounded ${i <= active ? 'bg-cyan-500' : 'bg-white/10'}`} />
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}