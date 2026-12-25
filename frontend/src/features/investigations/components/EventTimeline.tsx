import { useState } from 'react';
import { ChevronDown, ChevronRight, FileText, Hash, Paperclip, ExternalLink, Camera } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { StageEvidence, TimelineEvent } from '@/types/investigations';
import { outcomeTone, stageIconColor } from '../lib/theme';
import { stageIcon, stageLabel } from '../lib/icons';

const evidenceIcon = (type: StageEvidence['type']) => {
  switch (type) {
    case 'hash': return Hash;
    case 'attachment': return Paperclip;
    case 'external': return ExternalLink;
    case 'snapshot': return Camera;
    default: return FileText;
  }
};

const EvidenceRow = ({ e }: { e: StageEvidence }) => {
  const Icon = evidenceIcon(e.type);
  return (
    <div className="rounded-md border border-[hsl(var(--border))] bg-black/20 p-2 text-[11px]">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <Icon size={12} className="text-cyan-400" />
          <span className="text-slate-200">{e.label}</span>
        </div>
        <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">{e.type}</span>
      </div>
      <code className="mt-1 block truncate font-mono text-[10px] text-cyan-300">{e.ref}</code>
      {e.preview && <p className="mt-1 text-[11px] italic text-slate-500">“{e.preview}”</p>}
    </div>
  );
};

const TimelineItem = ({ ev, last }: { ev: TimelineEvent; last: boolean }) => {
  const [open, setOpen] = useState(true);
  const Icon = stageIcon(ev.stage);
  const color = stageIconColor[ev.stage];

  return (
    <li id={ev.id} className="relative pl-10">
      {/* vertical line */}
      {!last && <span className="absolute left-[15px] top-7 h-full w-px bg-[hsl(var(--border))]" />}

      {/* stage marker */}
      <div className={`absolute left-0 top-1 flex h-8 w-8 items-center justify-center rounded-full border border-[hsl(var(--border))] bg-[hsl(var(--surface))] ${color}`}>
        <Icon size={14} />
      </div>

      <div className="rounded-lg border border-[hsl(var(--border))] bg-[hsl(var(--surface))] p-3">
        <button onClick={() => setOpen((v) => !v)} className="flex w-full items-start justify-between gap-2 text-left">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className={`text-[10px] font-semibold uppercase tracking-wider ${color}`}>{stageLabel(ev.stage)}</span>
              {ev.outcome && (
                <span className={`text-[10px] uppercase ${outcomeTone[ev.outcome]}`}>{ev.outcome}</span>
              )}
            </div>
            <p className="mt-0.5 text-sm font-medium">{ev.title}</p>
            <p className="text-[11px] text-slate-500">
              {new Date(ev.at).toLocaleTimeString()} · actor {ev.actor}
            </p>
          </div>
          {open ? <ChevronDown size={14} className="shrink-0 text-slate-500" /> : <ChevronRight size={14} className="shrink-0 text-slate-500" />}
        </button>

        {open && (
          <div className="mt-2 space-y-2">
            <p className="text-xs text-slate-400">{ev.detail}</p>
            {ev.evidence && ev.evidence.length > 0 && (
              <div>
                <p className="mb-1 text-[10px] uppercase tracking-wider text-slate-500">Evidence</p>
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                  {ev.evidence.map((e) => <EvidenceRow key={e.id} e={e} />)}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </li>
  );
};

export default function EventTimeline({ events }: { events: TimelineEvent[] }) {
  return (
    <Card title="Event Timeline" subtitle={`${events.length} stages · chain of evidence`}>
      <ol className="space-y-3">
        {events.map((ev, i) => (
          <TimelineItem key={ev.id} ev={ev} last={i === events.length - 1} />
        ))}
      </ol>
    </Card>
  );
}
