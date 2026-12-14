import { useState } from 'react';
import {
  ShieldCheck, ShieldAlert, Globe, Lock, User, Wrench, ChevronDown, ChevronRight, Fingerprint,
} from 'lucide-react';
import type { ContextSegment, TrustLevel } from '@/types/context-analysis';
import { trustTheme, roleAccent } from '../lib/trustTheme';
import { contextAnalysis } from '@/services/mock/context-analysis';

const roleIcon = {
  system: Lock,
  user: User,
  assistant: User,
  tool: Wrench,
  external: Globe,
};

const Segment = ({
  seg, expanded, onToggle,
}: { seg: ContextSegment; expanded: boolean; onToggle: () => void }) => {
  const t = trustTheme[seg.trust];
  const Icon = roleIcon[seg.role];
  const trusted = seg.trust === 'trusted' && seg.provenance?.verified;

  return (
    <div className={`rounded-xl border ${t.border} ${t.bg} overflow-hidden`}>
      <button onClick={onToggle} className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left">
        <div className="flex min-w-0 items-center gap-3">
          <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${t.bg} ${t.text}`}>
            <Icon size={16} />
          </span>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <p className={`text-sm font-semibold ${t.text}`}>{seg.label}</p>
              <span className={`rounded px-1.5 py-0.5 text-[10px] uppercase tracking-wide ${t.bg} ${t.text}`}>
                {t.label}
              </span>
              <span className={`text-[11px] ${roleAccent[seg.role]}`}>{seg.role}</span>
            </div>
            <p className="mt-0.5 truncate text-xs text-slate-400">{seg.content}</p>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-3 text-[11px] text-slate-400">
          <span className="tabular-nums">{seg.tokens} tok</span>
          <span className={`tabular-nums ${seg.riskContribution >= 70 ? 'text-red-400' : seg.riskContribution >= 40 ? 'text-yellow-400' : 'text-emerald-400'}`}>
            risk {seg.riskContribution}
          </span>
          {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </div>
      </button>

      {expanded && (
        <div className="border-t border-white/5 px-4 py-3">
          <p className="mb-1 text-[11px] uppercase tracking-wider text-slate-500">Content</p>
          <pre className="mb-3 whitespace-pre-wrap break-words rounded-md bg-black/40 p-2.5 font-mono text-[12px] leading-relaxed text-slate-200">
            {seg.content}
          </pre>

          <p className="mb-1 flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-500">
            <Fingerprint size={12} /> Provenance
          </p>
          {seg.provenance ? (
            <div className="grid grid-cols-2 gap-2 text-[11px] text-slate-300">
              <div><span className="text-slate-500">source </span>{seg.provenance.source}</div>
              <div><span className="text-slate-500">id </span><span className="font-mono">{seg.provenance.sourceId}</span></div>
              <div className="flex items-center gap-1">
                <span className="text-slate-500">verified </span>
                {seg.provenance.verified ? (
                  <span className="inline-flex items-center gap-1 text-emerald-400"><ShieldCheck size={12} /> yes</span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-red-400"><ShieldAlert size={12} /> no</span>
                )}
              </div>
              <div><span className="text-slate-500">at </span>{new Date(seg.provenance.fetchedAt).toLocaleString()}</div>
              {seg.provenance.verifiedBy && (
                <div className="col-span-2"><span className="text-slate-500">verifiedBy </span>{seg.provenance.verifiedBy}</div>
              )}
              {seg.provenance.signatureHash && (
                <div className="col-span-2"><span className="text-slate-500">signature </span><span className="font-mono">{seg.provenance.signatureHash}</span></div>
              )}
            </div>
          ) : (
            <p className="text-[11px] text-red-400">No provenance — cannot be trusted.</p>
          )}

          {!trusted && seg.trust === 'trusted' && (
            <p className="mt-2 rounded bg-red-500/10 px-2 py-1 text-[11px] text-red-400">
              ⚠ Marked trusted but provenance not verified — backend must confirm.
            </p>
          )}
        </div>
      )}
    </div>
  );
};

export default function ContextInspectionViewer() {
  const [expanded, setExpanded] = useState<Set<string>>(new Set(['seg_user']));
  const toggle = (id: string) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });

  return (
    <div className="rounded-xl border border-[hsl(var(--border))] bg-[hsl(var(--surface))] p-4">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold">Context Inspection Viewer</h3>
          <p className="text-xs text-[hsl(var(--muted))]">
            Trust boundary view — {contextAnalysis.segments.length} segments
          </p>
        </div>
        <div className="flex items-center gap-3 text-[11px]">
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-emerald-400" /> Trusted</span>
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-red-400" /> Untrusted</span>
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-purple-400" /> External</span>
        </div>
      </div>

      <div className="space-y-2">
        {contextAnalysis.segments.map((s) => (
          <Segment key={s.id} seg={s} expanded={expanded.has(s.id)} onToggle={() => toggle(s.id)} />
        ))}
      </div>
    </div>
  );
}