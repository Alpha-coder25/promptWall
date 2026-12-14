import { Search, Pause, Play, Filter } from 'lucide-react';
import Button from '@/components/ui/Button';
import type { EnforcementDecision, ThreatCategory } from '@/types/live-monitor';

interface Props {
  search: string;
  onSearch: (v: string) => void;
  decision: EnforcementDecision | 'all';
  onDecision: (v: EnforcementDecision | 'all') => void;
  threat: ThreatCategory | 'all';
  onThreat: (v: ThreatCategory | 'all') => void;
  paused: boolean;
  onTogglePause: () => void;
}

const decisions: (EnforcementDecision | 'all')[] = ['all', 'Allow', 'Block', 'Redact', 'Escalate', 'Review'];
const threats: (ThreatCategory | 'all')[] = ['all', 'Prompt Injection', 'PII Leakage', 'Data Exfiltration', 'Jailbreak', 'Toxic Content', 'None'];

export default function EventFilters({
  search, onSearch, decision, onDecision, threat, onThreat, paused, onTogglePause,
}: Props) {
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[hsl(var(--border))] bg-[hsl(var(--surface))] p-3">
      <div className="flex flex-1 items-center gap-2 rounded-lg bg-[hsl(var(--surface-2))] px-3 py-1.5">
        <Search size={14} className="text-slate-500" />
        <input
          value={search}
          onChange={(e) => onSearch(e.target.value)}
          placeholder="Search request ID, app, agent..."
          className="w-full bg-transparent text-sm placeholder:text-slate-500 focus:outline-none"
        />
      </div>

      <div className="flex items-center gap-1.5 text-xs text-slate-400">
        <Filter size={14} />
        <select
          value={decision}
          onChange={(e) => onDecision(e.target.value as any)}
          className="rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1.5 text-xs"
        >
          {decisions.map((d) => <option key={d} value={d}>{d === 'all' ? 'All decisions' : d}</option>)}
        </select>
        <select
          value={threat}
          onChange={(e) => onThreat(e.target.value as any)}
          className="rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1.5 text-xs"
        >
          {threats.map((t) => <option key={t} value={t}>{t === 'all' ? 'All threats' : t}</option>)}
        </select>
      </div>

      <Button
        variant={paused ? 'primary' : 'outline'}
        size="sm"
        icon={paused ? <Play size={14} /> : <Pause size={14} />}
        onClick={onTogglePause}
      >
        {paused ? 'Resume' : 'Pause'}
      </Button>
    </div>
  );
}