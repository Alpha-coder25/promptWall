import { useEffect, useRef } from 'react';
import type { LiveEvent } from '@/types/live-monitor';
import RiskBadge from './RiskBadge';
import DecisionBadge from './DecisionBadge';

interface Props {
  events: LiveEvent[];
  activeId?: string;
  onSelect: (e: LiveEvent) => void;
}

const threatTone = (t: string) =>
  t === 'None' ? 'text-slate-400'
  : t === 'Prompt Injection' ? 'text-red-400'
  : t === 'PII Leakage' ? 'text-yellow-400'
  : t === 'Data Exfiltration' ? 'text-purple-400'
  : t === 'Jailbreak' ? 'text-cyan-400'
  : 'text-orange-400';

export default function EventStreamTable({ events, activeId, onSelect }: Props) {
  const scrollRef = useRef<HTMLDivElement>(null);

  return (
    <div className="rounded-xl border border-[hsl(var(--border))] bg-[hsl(var(--surface))]">
      <div className="grid grid-cols-[140px_1fr_1fr_130px_70px_120px_90px_100px] gap-3 border-b border-[hsl(var(--border))] px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))]">
        <span>Request ID</span>
        <span>Application</span>
        <span>Agent</span>
        <span>Threat</span>
        <span>Risk</span>
        <span>Decision</span>
        <span>Latency</span>
        <span>Time</span>
      </div>

      <div ref={scrollRef} className="max-h-[calc(100vh-320px)] overflow-y-auto">
        {events.length === 0 && (
          <p className="p-8 text-center text-sm text-[hsl(var(--muted))]">No events match the filters.</p>
        )}
        {events.map((e) => {
          const active = e.id === activeId;
          return (
            <button
              key={e.id}
              onClick={() => onSelect(e)}
              className={`grid w-full grid-cols-[140px_1fr_1fr_130px_70px_120px_90px_100px] gap-3 border-b border-[hsl(var(--border))]/60 px-4 py-2.5 text-left text-xs transition-colors hover:bg-white/5 ${
                active ? 'bg-cyan-500/10' : ''
              }`}
            >
              <span className="font-mono text-[11px] text-cyan-400">{e.id}</span>
              <span className="truncate">{e.application}</span>
              <span className="truncate text-slate-400">{e.agent}</span>
              <span className={`truncate ${threatTone(e.threatCategory)}`}>{e.threatCategory}</span>
              <span><RiskBadge score={e.riskScore} /></span>
              <span><DecisionBadge decision={e.decision} /></span>
              <span className="tabular-nums text-slate-400">{e.latencyMs}ms</span>
              <span className="text-slate-500">{new Date(e.timestamp).toLocaleTimeString()}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}