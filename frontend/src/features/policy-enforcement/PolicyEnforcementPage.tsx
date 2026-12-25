import { RefreshCw, Scale } from 'lucide-react';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { useFetch } from '@/lib/useFetch';
import type { PolicyEnforcementData } from '@/types/policy-enforcement';

const actionTone: Record<string, 'emerald' | 'amber' | 'red' | 'slate'> = {
  allow: 'emerald',
  deny: 'red',
  deny_always: 'red',
  require_approval: 'amber',
  needs_approval: 'amber',
};

const decisionTone: Record<string, 'emerald' | 'amber' | 'red' | 'slate'> = {
  allow: 'emerald',
  deny: 'red',
  needs_approval: 'amber',
  error: 'red',
};

export default function PolicyEnforcementPage() {
  const { data, error, loading, reload } = useFetch<PolicyEnforcementData>(
    '/admin/policy-enforcement',
  );
  const active = data?.active_rule_pack ?? null;

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Scale size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Policy Enforcement</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Active rule pack, version history and real tool-call decisions
          </p>
        </div>
        <button
          onClick={reload}
          className="flex items-center gap-1 text-sm text-slate-400 hover:text-white"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {loading && <div className="text-sm text-slate-400">Loading policy data...</div>}
      {error && <div className="text-sm text-red-400">{error}</div>}

      {!loading && !error && data && !data.has_activity && (
        <Card title="No policy activity yet" subtitle="No rule packs or tool decisions recorded">
          <p className="text-sm text-[hsl(var(--muted))]">
            Activate a rule pack or run the agent demo, then press Refresh.
          </p>
        </Card>
      )}

      {!loading && !error && data && data.has_activity && (
        <>
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card
              title="Active Rule Pack"
              subtitle={
                active
                  ? `${active.pack} · version ${active.version} · ${active.rules?.length ?? 0} rules`
                  : 'No active rule pack'
              }
            >
              {!active ? (
                <p className="text-sm text-[hsl(var(--muted))]">No active rule pack is set.</p>
              ) : (
                <>
                  <p className="mb-3 text-xs text-slate-400">
                    {active.description || 'No description.'} Updated by {active.created_by}
                    {active.created_at ? ` at ${new Date(active.created_at).toLocaleString()}` : ''}.
                  </p>
                  <ul className="space-y-2">
                    {(active.rules ?? []).map((rule) => (
                      <li key={rule.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="font-mono text-sm text-cyan-300">{rule.id}</p>
                            <p className="mt-0.5 text-xs text-slate-400">
                              {rule.description || 'No description.'}
                            </p>
                          </div>
                          <div className="flex shrink-0 flex-col items-end gap-1">
                            <Badge tone={actionTone[rule.action || ''] || 'slate'}>
                              {rule.action || 'unknown'}
                            </Badge>
                            {rule.severity && (
                              <span className="text-[11px] uppercase text-slate-500">{rule.severity}</span>
                            )}
                          </div>
                        </div>
                        {rule.when && (
                          <code className="mt-1.5 block overflow-x-auto whitespace-pre rounded bg-black/40 px-2 py-1 text-[10px] text-slate-400">
                            when {JSON.stringify(rule.when)}
                          </code>
                        )}
                      </li>
                    ))}
                    {(active.rules ?? []).length === 0 && (
                      <li className="text-xs text-[hsl(var(--muted))]">This pack has no rules.</li>
                    )}
                  </ul>
                </>
              )}
            </Card>

            <div className="space-y-4">
              <Card title="Tool Decision Counts" subtitle="All recorded gate decisions">
                <ul className="space-y-2">
                  {data.decision_counts.map((item) => (
                    <li
                      key={item.decision}
                      className="flex items-center justify-between rounded-md border border-[hsl(var(--border))] p-2.5 text-xs"
                    >
                      <Badge tone={decisionTone[item.decision] || 'slate'}>{item.decision}</Badge>
                      <span className="tabular-nums text-slate-300">{item.count}</span>
                    </li>
                  ))}
                </ul>
              </Card>

              <Card title="Rule Pack Versions" subtitle={`${data.packs.length} version(s) stored`}>
                {data.packs.length === 0 ? (
                  <p className="text-xs text-[hsl(var(--muted))]">No rule pack versions.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {data.packs.map((pack) => (
                      <li
                        key={pack.id}
                        className="flex items-center justify-between gap-2 rounded-md border border-[hsl(var(--border))] p-2 text-xs"
                      >
                        <div>
                          <p className="text-slate-200">
                            {pack.pack} <span className="text-slate-500">v{pack.version}</span>
                          </p>
                          <p className="text-[11px] text-slate-500">
                            {pack.created_by}
                            {pack.created_at ? ` · ${new Date(pack.created_at).toLocaleString()}` : ''}
                          </p>
                        </div>
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] uppercase ${
                            pack.active
                              ? 'bg-emerald-500/10 text-emerald-400'
                              : 'bg-white/5 text-slate-500'
                          }`}
                        >
                          {pack.active ? 'active' : 'inactive'}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </div>
          </div>

          <Card
            title="Recent Tool Decisions"
            subtitle={`${data.recent_decisions.length} latest decisions from the gate`}
          >
            {data.recent_decisions.length === 0 ? (
              <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">
                No tool decisions recorded.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="text-[11px] uppercase tracking-wider text-[hsl(var(--muted))]">
                    <tr className="border-b border-[hsl(var(--border))]">
                      <th className="py-2">Time</th>
                      <th className="py-2">Agent</th>
                      <th className="py-2">Tool</th>
                      <th className="py-2">Arguments</th>
                      <th className="py-2">Decision</th>
                      <th className="py-2">Rules</th>
                      <th className="py-2">Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_decisions.map((call) => (
                      <tr key={call.id} className="border-b border-[hsl(var(--border))]/60">
                        <td className="py-2 text-slate-500">
                          {new Date(call.created_at).toLocaleString()}
                        </td>
                        <td className="py-2">{call.agent}</td>
                        <td className="py-2 font-mono text-cyan-300">{call.tool_name}</td>
                        <td className="max-w-[220px] truncate py-2 font-mono text-[11px] text-slate-400">
                          {JSON.stringify(call.arguments)}
                        </td>
                        <td className="py-2">
                          <Badge tone={decisionTone[call.decision] || 'slate'}>{call.decision}</Badge>
                        </td>
                        <td className="py-2 font-mono text-[11px] text-slate-400">
                          {call.matched_rule_ids.length > 0 ? call.matched_rule_ids.join(', ') : '—'}
                        </td>
                        <td className="max-w-[280px] py-2 text-slate-400">{call.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
