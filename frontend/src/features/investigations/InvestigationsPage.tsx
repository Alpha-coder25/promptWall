import { Search } from 'lucide-react';
import IncidentOverview from './components/IncidentOverview';
import EventTimeline from './components/EventTimeline';
import StageNav from './components/StageStageNav';
import EvidenceReferences from './components/EvidenceReferences';
import { investigation } from '@/services/mock/investigations';

export default function InvestigationsPage() {
  const { summary, timeline } = investigation;

  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center gap-2">
          <Search size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Investigation &amp; Forensics</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))]">
          End-to-end forensic workspace — from initial request to sealed evidence bundle
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_360px]">
        <div className="space-y-4">
          <IncidentOverview summary={summary} />
          <StageNav events={timeline} onJump={() => {}} />
          <EventTimeline events={timeline} />
        </div>

        <div className="space-y-4">
          <EvidenceReferences events={timeline} />
        </div>
      </div>
    </div>
  );
}
