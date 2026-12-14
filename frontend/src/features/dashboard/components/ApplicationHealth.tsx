import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { apps } from '@/services/mock/dashboard';

const tone = { healthy: 'success', degraded: 'medium', down: 'critical' } as const;

export default function ApplicationHealth() {
  return (
    <Card title="Application Health" subtitle="Monitored AI applications">
      <ul className="divide-y divide-[hsl(var(--border))]">
        {apps.map((a) => (
          <li key={a.id} className="flex items-center justify-between py-3">
            <div>
              <p className="text-sm font-medium">{a.name}</p>
              <p className="text-xs text-[hsl(var(--muted))]">
                uptime {a.uptime}% · {a.latencyMs}ms · err {a.errorRate}%
              </p>
            </div>
            <Badge tone={tone[a.status]}>{a.status}</Badge>
          </li>
        ))}
      </ul>
    </Card>
  );
}