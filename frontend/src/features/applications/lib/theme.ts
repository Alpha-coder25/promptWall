import type { HealthStatus } from '@/types/applications';

export const envTheme: Record<string, string> = {
  production: 'bg-red-500/10 text-red-400 border-red-500/30',
  staging: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
  development: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30',
};

export const envClass = (environment: string) =>
  envTheme[environment] ?? 'bg-slate-500/10 text-slate-300 border-slate-500/30';

export const healthTheme: Record<HealthStatus, string> = {
  healthy: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  degraded: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
  down: 'bg-red-500/10 text-red-400 border-red-500/30',
};
