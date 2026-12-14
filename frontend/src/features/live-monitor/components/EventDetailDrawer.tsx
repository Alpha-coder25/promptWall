import { X, Shield, AlertTriangle, Cpu, FileText, Scale } from 'lucide-react';
import type { LiveEventDetail } from '@/types/live-monitor';
import RiskBadge from './RiskBadge';
import DecisionBadge from './DecisionBadge';

interface Props {
  detail: LiveEventDetail | null;
  onClose: () => void;
}

const Section = ({ icon: Icon, title, children }: { icon: any; title: string; children: React.ReactNode }) => (
  <section className="border-b border-[hsl(var(--border))] px-5 py-4 last:border-b-0">
    <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[hsl(var(--muted))]">
      <Icon size={14} /> {title}
    </div>
    {children}
  </section>
);

const sevTone: Record<string, string> = {
  critical: 'text-red-400',
  high: 'text-orange-400',
  medium: 'text-yellow-400',
  low: 'text-blue-400',
};

const outcomeTone: Record<string, string> = {
  pass: 'text-emerald-400',
  fail: 'text-red-400',
  warn: 'text-yellow-400',
};

export default function EventDetailDrawer({ detail, onClose }: Props) {
  const open = !!detail;
  return (
    <>
      {/* backdrop */}
      <div
        onClick={onClose}
        className={`fixed inset-0 z-40 bg-black/50 transition-opacity ${open ? 'opacity-100' : 'pointer-events-none opacity-0'}`}
      />
      {/* drawer */}
      <aside
        className={`fixed right-0 top-0 z-50 h-full w-full max-w-md overflow-y-auto border-l border-[hsl(var(--border))] bg-[hsl(var(--surface))] transition-transform ${
          open ? 'translate-x-0' : 'translate-x-full'
        }`}
      >
        {detail && (
          <>
            <header className="sticky top-0 z-10 flex items-center justify-between border-b border-[hsl(var(--border))] bg-[hsl(var(--surface))] px-5 py-3">
              <div>
                <p className="font-mono text-xs text-cyan-400">{detail.id}</p>
                <p className="text-sm font-semibold">{detail.application} · {detail.agent}</p>
              </div>
              <button onClick={onClose} className="rounded-md p-1 text-slate-400 hover:bg-white/5">
                <X size={18} />
              </button>
            </header>

            {/* 1. Request details */}
            <Section icon={FileText} title="1 · Request Details">
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div><p className="text-slate-500">Threat</p><p>{detail.threatCategory}</p></div>
                <div><p className="text-slate-500">Risk Score</p><RiskBadge score={detail.riskScore} /></div>
                <div><p className="text-slate-500">Decision</p><DecisionBadge decision={detail.decision} /></div>
                <div><p className="text-slate-500">Latency</p><p className="tabular-nums">{detail.latencyMs}ms</p></div>
                <div className="col-span-2"><p className="text-slate-500">Timestamp</p><p>{new Date(detail.timestamp).toLocaleString()}</p></div>
              </div>
            </Section>

            {/* 2. Normalized input */}
            <Section icon={Cpu} title="2 · Normalized Input">
              <p className="mb-2 text-xs text-slate-500">Raw</p>
              <pre className="mb-3 overflow-x-auto rounded-md bg-black/40 p-2 text-[11px] text-slate-300">{detail.rawInput}</pre>
              <p className="mb-2 text-xs text-slate-500">Normalized</p>
              <pre className="overflow-x-auto rounded-md bg-black/40 p-2 text-[11px] text-cyan-300">{detail.normalizedInput}</pre>
            </Section>

            {/* 3. Detection signals */}
            <Section icon={AlertTriangle} title="3 · Detection Signals">
              {detail.detectionSignals.length === 0 && <p className="text-xs text-slate-500">No signals detected.</p>}
              <ul className="space-y-2">
                {detail.detectionSignals.map((s) => (
                  <li key={s.id} className="rounded-md border border-[hsl(var(--border))] p-2">
                    <div className="flex items-center justify-between">
                      <p className={`text-xs font-medium ${sevTone[s.severity]}`}>{s.name}</p>
                      <span className="text-[11px] text-slate-400">{(s.confidence * 100).toFixed(0)}%</span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-400">{s.description}</p>
                  </li>
                ))}
              </ul>
            </Section>

            {/* 4. Context */}
            <Section icon={Shield} title="4 · Context Information">
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div><p className="text-slate-500">User</p><p className="font-mono">{detail.context.userId}</p></div>
                <div><p className="text-slate-500">Session</p><p className="font-mono">{detail.context.sessionId}</p></div>
                <div><p className="text-slate-500">Model</p><p>{detail.context.model}</p></div>
                <div><p className="text-slate-500">IP</p><p className="font-mono">{detail.context.ipAddress}</p></div>
                <div><p className="text-slate-500">Region</p><p>{detail.context.region}</p></div>
                <div><p className="text-slate-500">Device</p><p>{detail.context.device}</p></div>
                <div className="col-span-2"><p className="text-slate-500">Tokens</p><p>in {detail.context.tokens.input} / out {detail.context.tokens.output}</p></div>
              </div>
            </Section>

            {/* 5. Policy evaluation */}
            <Section icon={Scale} title="5 · Policy Evaluation">
              <ul className="space-y-2">
                {detail.policyEvaluations.map((p) => (
                  <li key={p.policyId} className="rounded-md border border-[hsl(var(--border))] p-2">
                    <div className="flex items-center justify-between">
                      <p className="text-xs font-medium">{p.policyName}</p>
                      <span className={`text-[11px] font-semibold uppercase ${outcomeTone[p.outcome]}`}>{p.outcome}</span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-400">{p.detail}</p>
                  </li>
                ))}
              </ul>
            </Section>

            {/* 6. Final decision */}
            <Section icon={Shield} title="6 · Final Decision">
              <div className="rounded-md bg-black/40 p-3">
                <DecisionBadge decision={detail.decision} />
                <p className="mt-2 text-xs text-slate-300">{detail.finalReasoning}</p>
                {detail.redactedFields && (
                  <p className="mt-2 text-[11px] text-yellow-400">Redacted: {detail.redactedFields.join(', ')}</p>
                )}
              </div>
            </Section>
          </>
        )}
      </aside>
    </>
  );
}