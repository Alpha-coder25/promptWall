import { RefreshCw, ScanSearch, ShieldAlert } from 'lucide-react';
import ContextInspectionViewer from './components/ContextInspectionViewer';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { useFetch } from '@/lib/useFetch';
import type { ContextAnalysis } from '@/types/context-analysis';

const riskTone = {
  critical: 'critical',
  high: 'high',
  medium: 'medium',
  low: 'low',
} as const;

const decisionTone: Record<string, 'emerald' | 'amber' | 'red' | 'slate'> = {
  allow: 'emerald',
  sanitize: 'amber',
  block: 'red',
  deny: 'red',
  needs_approval: 'amber',
  error: 'red',
};

export default function ContextAnalysisPage() {
  const { data, error, loading, reload } = useFetch<ContextAnalysis>('/admin/context-analysis');
  const analysis = data;
  const request = analysis?.request ?? null;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <ScanSearch size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Context Analysis</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Real request provenance, trust levels, flags and risk factors
          </p>
        </div>
        <div className="flex items-center gap-3">
          {request && (
            <p className="text-xs text-[hsl(var(--muted))]">
              {request.id.slice(0, 12)} · decision {request.decision} · score{' '}
              {Math.round(request.final_score * 100)}/100 · {request.latency_ms}ms
            </p>
          )}
          <button
            onClick={reload}
            className="flex items-center gap-1 text-sm text-slate-400 hover:text-white"
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {loading && <div className="text-sm text-slate-400">Loading context analysis...</div>}
      {error && <div className="text-sm text-red-400">{error}</div>}

      {!loading && !error && analysis && !analysis.has_activity && (
        <Card title="No request yet" subtitle="Nothing has been inspected for this project">
          <p className="text-sm text-[hsl(var(--muted))]">
            Run an agent demo, for example
            <code className="mx-1 rounded bg-black/30 px-1.5 py-0.5 text-xs">python demo/llm_agents.py</code>,
            then press Refresh. Real segments and risk factors appear here.
          </p>
        </Card>
      )}

      {!loading && !error && analysis && analysis.has_activity && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Card>
              <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Overall trust</p>
              <p className="mt-2 text-2xl font-semibold tabular-nums">{analysis.overall_trust_score}/100</p>
              <p className="mt-1 text-xs text-[hsl(var(--muted))]">computed from the request risk score</p>
            </Card>
            <Card>
              <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Risk level</p>
              <p className="mt-2">
                <Badge tone={riskTone[analysis.overall_risk]}>{analysis.overall_risk}</Badge>
              </p>
              {request && (
                <p className="mt-1 text-xs capitalize text-[hsl(var(--muted))]">
                  request decision: {request.decision}
                </p>
              )}
            </Card>
            <Card>
              <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Segments</p>
              <p className="mt-2 text-2xl font-semibold tabular-nums">{analysis.segments.length}</p>
            </Card>
            <Card>
              <p className="text-xs uppercase tracking-wider text-[hsl(var(--muted))]">Denied / held tools</p>
              <p className="mt-2 text-2xl font-semibold tabular-nums">
                {analysis.tools.filter((t) => t.decision === 'deny' || t.decision === 'needs_approval').length}
              </p>
            </Card>
          </div>

          <ContextInspectionViewer
            segments={analysis.segments}
            requestCreatedAt={request?.created_at ?? analysis.generated_at}
          />

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <Card title="Risk Factors" subtitle="Detection signals from this request">
              {analysis.risk_factors.length === 0 ? (
                <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">
                  No detection signals for this request.
                </p>
              ) : (
                <ul className="space-y-2">
                  {analysis.risk_factors.map((f) => (
                    <li key={f.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-sm font-medium">{f.factor}</p>
                        <Badge tone={riskTone[f.severity]}>{f.severity}</Badge>
                      </div>
                      <p className="mt-1 text-xs text-slate-400">{f.detail}</p>
                      {f.preview && (
                        <code className="mt-1.5 block truncate rounded bg-black/40 px-2 py-0.5 text-[11px] text-cyan-300">
                          {f.preview}
                        </code>
                      )}
                      <p className="mt-1 text-[11px] text-[hsl(var(--muted))]">weight {f.weight}</p>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card title="Tool Calls" subtitle="Recent tool calls in this project (not linked to a request)">
              {analysis.tools.length === 0 ? (
                <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">
                  No tool calls recorded.
                </p>
              ) : (
                <ul className="space-y-2">
                  {analysis.tools.map((t) => (
                    <li key={t.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
                      <div className="flex items-center justify-between gap-2">
                        <p className="font-mono text-sm text-cyan-300">{t.tool_name}</p>
                        <Badge tone={decisionTone[t.decision] || 'slate'}>{t.decision}</Badge>
                      </div>
                      <code className="mt-1 block truncate text-[11px] text-slate-400">
                        {JSON.stringify(t.args)}
                      </code>
                      <p className="mt-1 flex items-center gap-1.5 text-[11px] text-[hsl(var(--muted))]">
                        {t.decision === 'deny' && <ShieldAlert size={12} className="text-red-400" />}
                        {t.agent} · {new Date(t.created_at).toLocaleTimeString()}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-500">{t.reason}</p>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
