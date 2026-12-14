import { useMemo, useState } from 'react';
import { Radio } from 'lucide-react';
import EventFilters from './components/EventFilters';
import EventStreamTable from './components/EventStreamTable';
import EventDetailDrawer from './components/EventDetailDrawer';
import { useLiveStream } from './hooks/useLiveStream';
import { makeDetail } from '@/services/mock/live-monitor';
import type { EnforcementDecision, LiveEvent, LiveEventDetail, ThreatCategory } from '@/types/live-monitor';

export default function LiveMonitorPage() {
  const [paused, setPaused] = useState(false);
  const { events } = useLiveStream(paused);
  const [search, setSearch] = useState('');
  const [decision, setDecision] = useState<EnforcementDecision | 'all'>('all');
  const [threat, setThreat] = useState<ThreatCategory | 'all'>('all');
  const [selected, setSelected] = useState<LiveEventDetail | null>(null);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return events.filter((e) => {
      if (decision !== 'all' && e.decision !== decision) return false;
      if (threat !== 'all' && e.threatCategory !== threat) return false;
      if (!q) return true;
      return (
        e.id.toLowerCase().includes(q) ||
        e.application.toLowerCase().includes(q) ||
        e.agent.toLowerCase().includes(q)
      );
    });
  }, [events, search, decision, threat]);

  const openEvent = (e: LiveEvent) => setSelected(makeDetail(e));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Radio size={18} className={paused ? 'text-slate-500' : 'animate-pulse text-cyan-400'} />
            <h1 className="text-xl font-semibold">Live Security Monitor</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Real-time stream of AI requests and enforcement decisions
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-400">
          <span>Showing <b className="text-slate-200">{filtered.length}</b> events</span>
          <span className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 ${paused ? 'border-slate-600 text-slate-400' : 'border-cyan-500/30 text-cyan-400'}`}>
            <span className={`h-1.5 w-1.5 rounded-full ${paused ? 'bg-slate-500' : 'animate-pulse bg-cyan-400'}`} />
            {paused ? 'Paused' : 'Live'}
          </span>
        </div>
      </div>

      <EventFilters
        search={search} onSearch={setSearch}
        decision={decision} onDecision={setDecision}
        threat={threat} onThreat={setThreat}
        paused={paused} onTogglePause={() => setPaused((p) => !p)}
      />

      <EventStreamTable
        events={filtered}
        activeId={selected?.id}
        onSelect={openEvent}
      />

      <EventDetailDrawer detail={selected} onClose={() => setSelected(null)} />
    </div>
  );
}