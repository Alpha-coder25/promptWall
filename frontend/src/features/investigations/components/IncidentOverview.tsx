import { AlertTriangle, User, Calendar, Tag, Link2 } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { IncidentSummary } from '@/types/investigations';
import { severityTheme, statusTheme } from '../lib/theme';

export default function IncidentOverview({ summary }: { summary: IncidentSummary }) {
  return (
    <Card
      title="Incident Overview"
      subtitle={summary.id}
      action={
        <div className="flex items-center gap-2">
          <span className={`rounded-md border px-2 py-0.5 text-[11px] uppercase ${severityTheme[summary.severity]}`}>
            <AlertTriangle size={10} className="mr-1 inline" /> {summary.severity}
          </span>
          <span className={`rounded-md border px-2 py-0.5 text-[11px] capitalize ${statusTheme[summary.status]}`}>
            {summary.status}
          </span>
        </div>
      }
    >
      <h2 className="mb-2 text-base font-semibold leading-snug">{summary.title}</h2>
      <p className="mb-3 text-xs text-slate-400">{summary.summary}</p>

      <div className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-2">
        <div className="flex items-center gap-2"><User size={12} className="text-slate-500" /><span className="text-slate-500">Assigned</span><span>{summary.assignedTo}</span></div>
        <div className="flex items-center gap-2"><Link2 size={12} className="text-slate-500" /><span className="text-slate-500">Request</span><span className="font-mono text-cyan-400">{summary.requestId}</span></div>
        <div className="flex items-center gap-2"><Calendar size={12} className="text-slate-500" /><span className="text-slate-500">Opened</span><span>{new Date(summary.createdAt).toLocaleString()}</span></div>
        <div className="flex items-center gap-2"><span className="text-slate-500">App</span><span>{summary.application}</span><span className="text-slate-600">·</span><span className="text-slate-400">{summary.agent}</span></div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-1.5">
        <Tag size={12} className="text-slate-500" />
        {summary.tags.map((t) => (
          <span key={t} className="rounded bg-white/5 px-2 py-0.5 text-[11px] text-slate-300">#{t}</span>
        ))}
      </div>
    </Card>
  );
}
