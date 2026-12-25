import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import type { SecurityEvent } from '@/types/dashboard';

const severityTone = {
  critical: 'critical',
  high: 'high',
  medium: 'medium',
  low: 'low',
} as const;

export default function RecentSecurityEvents({ events }: { events: SecurityEvent[] }) {
  return (
    <Card title="Recent Security Events" subtitle="Latest requests, tool calls, approvals and alerts">
      {events.length === 0 ? (
        <p className="py-6 text-center text-sm text-[hsl(var(--muted))]">No events recorded.</p>
      ) : (
        <ul className="divide-y divide-[hsl(var(--border))]">
          {events.map((e) => (
            <li key={e.id} className="flex items-start justify-between gap-3 py-3">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <Badge tone={severityTone[e.severity]}>{e.severity}</Badge>
                  <p className="truncate text-sm font-medium">{e.title}</p>
                </div>
                <p className="mt-1 text-xs text-[hsl(var(--muted))]">
                  {e.kind} · {e.time ? new Date(e.time).toLocaleString() : 'unknown time'}
                  {e.detail ? ` · ${e.detail}` : ''}
                </p>
              </div>
              <Badge tone={e.status === 'resolved' ? 'success' : 'high'}>{e.status}</Badge>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
