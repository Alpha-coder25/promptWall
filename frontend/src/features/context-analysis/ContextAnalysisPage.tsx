import { ScanSearch, ShieldAlert } from 'lucide-react';
import ContextInspectionViewer from './components/ContextInspectionViewer';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { contextAnalysis } from '@/services/mock/context-analysis';

const riskTone = {
  critical: 'critical',
  high: 'high',
  medium: 'medium',
  low: 'low',
} as const;

export default function ContextAnalysisPage() {
  const analysis = contextAnalysis;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <ScanSearch size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Context Analysis</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Inspect request provenance, trust boundaries, and contextual risk
          </p>
        </div>
        <p className="text-xs text-[hsl(var(--muted))]">
          {analysis.requestId} · {analysis.application} · {analysis.agent} · {analysis.model}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Overall trust</p>
          <p className="mt-2 text-2xl font-semibold tabular-nums">{analysis.overallTrustScore}/100</p>
        </Card>
        <Card>
          <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Risk level</p>
          <p className="mt-2">
            <Badge tone={riskTone[analysis.overallRisk]}>{analysis.overallRisk}</Badge>
          </p>
        </Card>
        <Card>
          <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Segments</p>
          <p className="mt-2 text-2xl font-semibold tabular-nums">{analysis.segments.length}</p>
        </Card>
        <Card>
          <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Blocked tools</p>
          <p className="mt-2 text-2xl font-semibold tabular-nums">
            {analysis.tools.filter((t) => t.outcome === 'blocked').length}
          </p>
        </Card>
      </div>

      <ContextInspectionViewer />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Card title="Risk Factors" subtitle="Weighted reasons for the current risk level">
          <ul className="space-y-2">
            {analysis.riskFactors.map((f) => (
              <li key={f.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-medium">{f.factor}</p>
                  <Badge tone={riskTone[f.severity]}>{f.severity}</Badge>
                </div>
                <p className="mt-1 text-xs text-slate-400">{f.detail}</p>
                <p className="mt-1 text-[11px] text-[hsl(var(--muted))]">weight {f.weight}</p>
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Tool Calls" subtitle="Trust of tool responses in this request">
          <ul className="space-y-2">
            {analysis.tools.map((t) => (
              <li key={t.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="font-mono text-sm text-cyan-300">{t.toolName}</p>
                  <Badge tone={t.outcome === 'blocked' ? 'critical' : t.outcome === 'error' ? 'high' : 'emerald'}>
                    {t.outcome}
                  </Badge>
                </div>
                <code className="mt-1 block truncate text-[11px] text-slate-400">{t.args}</code>
                <p className="mt-1 flex items-center gap-1.5 text-[11px] text-[hsl(var(--muted))]">
                  {t.outcome === 'blocked' && <ShieldAlert size={12} className="text-red-400" />}
                  return trust {t.returnedTrust} · {t.latencyMs} ms
                </p>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
