import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import type { AgentActivityRow } from '@/types/dashboard';

const tone = { active: 'success', quarantined: 'critical', disabled: 'slate' } as const;

export default function AgentActivity({ agents }: { agents: AgentActivityRow[] }) {
  return (
    <Card title="Agent Activity" subtitle="Agents in this project and their real tool calls">
      {agents.length === 0 ? (
        <p className="py-6 text-center text-sm text-[hsl(var(--muted))]">No agents registered.</p>
      ) : (
        <ul className="divide-y divide-[hsl(var(--border))]">
          {agents.map((a) => (
            <li key={a.id} className="flex items-center justify-between gap-3 py-3">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">{a.name}</p>
                <p className="text-xs text-[hsl(var(--muted))]">
                  {a.toolCalls} tool call{a.toolCalls === 1 ? '' : 's'}
                  {a.denied > 0 ? ` · ${a.denied} denied` : ''}
                  {a.lastActivity ? ` · last ${new Date(a.lastActivity).toLocaleString()}` : ' · no activity yet'}
                </p>
              </div>
              <Badge tone={tone[a.status as keyof typeof tone] ?? 'slate'}>{a.status}</Badge>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
