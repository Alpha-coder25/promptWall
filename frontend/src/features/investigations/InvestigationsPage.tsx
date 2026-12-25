import { RefreshCw, Search } from 'lucide-react';
import Card from '@/components/ui/Card';
import { useFetch } from '@/lib/useFetch';
import IncidentOverview from './components/IncidentOverview';
import EventTimeline from './components/EventTimeline';
import StageNav from './components/StageStageNav';
import EvidenceReferences from './components/EvidenceReferences';
import type { Investigation } from '@/types/investigations';

interface InvestigationsData {
  generated_at: string;
  has_activity: boolean;
  investigation: Investigation | null;
}

export default function InvestigationsPage() {
  const { data, error, loading, reload } = useFetch<InvestigationsData>('/admin/investigations');
  const investigation = data?.investigation ?? null;
  const summary = investigation?.summary ?? null;
  const timeline = investigation?.timeline ?? [];

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Search size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Investigation &amp; Forensics</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Real request chain of evidence for the latest or most recent flagged request
          </p>
        </div>
        <button
          onClick={reload}
          className="flex items-center gap-1 text-sm text-slate-400 hover:text-white"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {loading && <div className="text-sm text-slate-400">Loading investigation...</div>}
      {error && <div className="text-sm text-red-400">{error}</div>}

      {!loading && !error && data && !data.has_activity && (
        <Card title="No requests yet" subtitle="Nothing has been inspected for this project">
          <p className="text-sm text-[hsl(var(--muted))]">
            Run an agent demo, for example
            <code className="mx-1 rounded bg-black/30 px-1.5 py-0.5 text-xs">python demo/llm_agents.py</code>,
            then press Refresh. Real evidence appears here.
          </p>
        </Card>
      )}

      {!loading && !error && summary && (
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_360px]">
          <div className="space-y-4">
            <IncidentOverview summary={summary} />
            <StageNav
              events={timeline}
              onJump={(id) => document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })}
            />
            <EventTimeline events={timeline} />
          </div>

          <div className="space-y-4">
            <EvidenceReferences events={timeline} />
          </div>
        </div>
      )}
    </div>
  );
}
