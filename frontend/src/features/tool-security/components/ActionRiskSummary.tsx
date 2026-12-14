import Card from '@/components/ui/Card';
import { tools } from '@/services/mock/tool-security';
import { riskTheme, authTheme } from '../lib/riskTheme';

export default function ActionRiskSummary() {
  const byRisk = {
    critical: tools.filter((t) => t.riskLevel === 'critical').length,
    high: tools.filter((t) => t.riskLevel === 'high').length,
    medium: tools.filter((t) => t.riskLevel === 'medium').length,
    low: tools.filter((t) => t.riskLevel === 'low').length,
  };
  const byAuth = {
    authorized: tools.filter((t) => t.authorization === 'authorized').length,
    pending: tools.filter((t) => t.authorization === 'pending').length,
    denied: tools.filter((t) => t.authorization === 'denied').length,
    expired: tools.filter((t) => t.authorization === 'expired').length,
  };

  return (
    <Card title="Action Risk & Authorization" subtitle="Registry breakdown">
      <div className="grid grid-cols-2 gap-3">
        <div>
          <p className="mb-2 text-[11px] uppercase tracking-wider text-slate-500">Risk level</p>
          <ul className="space-y-1">
            {(Object.keys(byRisk) as Array<keyof typeof byRisk>).map((k) => {
              const th = riskTheme[k];
              return (
                <li key={k} className="flex items-center justify-between text-xs">
                  <span className={`inline-flex items-center gap-1.5 ${th.text}`}>
                    <span className={`h-1.5 w-1.5 rounded-full ${th.text.replace('text-', 'bg-')}`} />
                    {k}
                  </span>
                  <span className="tabular-nums">{byRisk[k]}</span>
                </li>
              );
            })}
          </ul>
        </div>
        <div>
          <p className="mb-2 text-[11px] uppercase tracking-wider text-slate-500">Authorization</p>
          <ul className="space-y-1">
            {(Object.keys(byAuth) as Array<keyof typeof byAuth>).map((k) => {
              const th = authTheme[k];
              return (
                <li key={k} className="flex items-center justify-between text-xs">
                  <span className={th.text}>{k}</span>
                  <span className="tabular-nums">{byAuth[k]}</span>
                </li>
              );
            })}
          </ul>
        </div>
      </div>
    </Card>
  );
}
