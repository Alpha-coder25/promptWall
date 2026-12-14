import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { recentEvents } from '@/services/mock/dashboard';

export default function RecentSecurityEvents() {
  return (
    <Card title="Recent Security Events" subtitle="Latest detections across apps">
      <ul className="divide-y divide-[hsl(var(--border))]">
        {recentEvents.map((e) => (
          <li key={e.id} className="flex items-start justify-between gap-3 py-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <Badge tone={e.severity}>{e.severity}</Badge>
                <p className="truncate text-sm font-medium">{e.title}</p>
              </div>
              <p className="mt-1 text-xs text-[hsl(var(--muted))]">{e.app} · {e.time}</p>
            </div>
            <Badge tone={e.status === 'resolved' ? 'success' : e.status === 'investigating' ? 'medium' : 'high'}>
              {e.status}
            </Badge>
          </li>
        ))}
      </ul>
    </Card>
  );
}