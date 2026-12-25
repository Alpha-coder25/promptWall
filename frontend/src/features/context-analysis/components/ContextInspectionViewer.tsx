import { useState } from 'react';
import {
  ShieldCheck, ShieldAlert, Globe, Lock, User, Wrench, ChevronDown, ChevronRight, Fingerprint,
} from 'lucide-react';
import type { ContextSegment } from '@/types/context-analysis';
import { trustTheme, roleAccent } from '../lib/trustTheme';

const roleIcon = {
  system: Lock,
  user: User,
  assistant: User,
  tool_output: Wrench,
  retrieved_document: Globe,
} as const;

const Segment = ({
  seg, expanded, onToggle, requestCreatedAt,
}: { seg: ContextSegment; expanded: boolean; onToggle: () => void; requestCreatedAt: string }) => {
  const t = trustTheme[seg.trust];
  const Icon = roleIcon[seg.channel as keyof typeof roleIcon] ?? User;
  const trusted = seg.trust === 'trusted' && seg.verified;
  const label = seg.role.charAt(0).toUpperCase() + seg.role.slice(1);

  return (
    <div className={`rounded-xl border ${t.border} ${t.bg} overflow-hidden`}>
      <button onClick={onToggle} className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left">
        <div className="flex min-w-0 items-center gap-3">
          <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${t.bg} ${t.text}`}>
            <Icon size={16} />
          </span>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <p className={`text-sm font-semibold ${t.text}`}>{label} message</p>
              <span className={`rounded px-1.5 py-0.5 text-[10px] uppercase tracking-wide ${t.bg} ${t.text}`}>
                {t.label}
              </span>
              <span className={`font-mono text-[11px] ${roleAccent[seg.channel] || 'text-slate-400'}`}>
                {seg.channel}
              </span>
            </div>
            <p className="mt-0.5 truncate text-xs text-slate-400">
              hash {seg.content_hash.slice(0, 16)}… · {seg.detections.length} detection(s)
              {seg.flags.length > 0 && ` · flags: ${seg.flags.join(', ')}`}
            </p>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-3 text-[11px] text-slate-400">
          <span className={`tabular-nums ${seg.risk_contribution >= 70 ? 'text-red-400' : seg.risk_contribution >= 40 ? 'text-yellow-400' : 'text-emerald-400'}`}>
            risk {seg.risk_contribution}
          </span>
          {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </div>
      </button>

      {expanded && (
        <div className="border-t border-white/5 px-4 py-3">
          <p className="mb-1 text-[11px] uppercase tracking-wider text-slate-500">Content</p>
          <pre className="mb-3 whitespace-pre-wrap break-words rounded-md bg-black/40 p-2.5 font-mono text-[12px] leading-relaxed text-slate-200">
            Content is not stored for this request (privacy). Hash: {seg.content_hash}
            {seg.detections.length > 0 && (
              <>
                {'\n\n'}Matched signals:
                {seg.detections.map((d) => (
                  `\n- ${d.category} · ${d.layer} · score ${Math.round(d.score * 100)}%`
                  + (d.signal ? ` · signal ${d.signal}` : '')
                  + (d.preview ? ` · preview "${d.preview}"` : '')
                ))}
              </>
            )}
          </pre>

          <p className="mb-1 flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-500">
            <Fingerprint size={12} /> Provenance
          </p>
          <div className="grid grid-cols-2 gap-2 text-[11px] text-slate-300">
            <div><span className="text-slate-500">channel </span>{seg.channel}</div>
            <div><span className="text-slate-500">source </span>{seg.source_id || seg.label_source}</div>
            <div className="flex items-center gap-1">
              <span className="text-slate-500">trust </span>
              {seg.verified ? (
                <span className="inline-flex items-center gap-1 text-emerald-400"><ShieldCheck size={12} /> yes</span>
              ) : (
                <span className="inline-flex items-center gap-1 text-red-400"><ShieldAlert size={12} /> no</span>
              )}
            </div>
            <div><span className="text-slate-500">at </span>{new Date(requestCreatedAt).toLocaleString()}</div>
            <div className="col-span-2"><span className="text-slate-500">content hash </span><span className="font-mono">{seg.content_hash}</span></div>
            {seg.flags.length > 0 && (
              <div className="col-span-2"><span className="text-slate-500">flags </span><span className="font-mono">{seg.flags.join(', ')}</span></div>
            )}
          </div>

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

interface Props {
  segments: ContextSegment[];
  requestCreatedAt: string;
}

export default function ContextInspectionViewer({ segments, requestCreatedAt }: Props) {
  const [expanded, setExpanded] = useState<Set<string>>(
    () => new Set(segments[0] ? [segments[0].id] : []),
  );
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
            Trust boundary view — {segments.length} segments
          </p>
        </div>
        <div className="flex items-center gap-3 text-[11px]">
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-emerald-400" /> Trusted</span>
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-yellow-400" /> Standard</span>
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-red-400" /> Untrusted</span>
        </div>
      </div>

      {segments.length === 0 ? (
        <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">
          No messages recorded for this request.
        </p>
      ) : (
        <div className="space-y-2">
          {segments.map((s) => (
            <Segment
              key={s.id}
              seg={s}
              expanded={expanded.has(s.id)}
              onToggle={() => toggle(s.id)}
              requestCreatedAt={requestCreatedAt}
            />
          ))}
        </div>
      )}
    </div>
  );
}
