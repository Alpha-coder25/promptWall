import type { Environment, HealthStatus } from '@/types/applications';

export const envTheme: Record<Environment, string> = {
  production: 'bg-red-500/10 text-red-400 border-red-500/30',
  staging: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
  development: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30',
};

export const healthTheme: Record<HealthStatus, string> = {
  healthy: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  degraded: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
  down: 'bg-red-500/10 text-red-400 border-red-500/30',
};

export const riskTierTheme: Record<string, string> = {
  critical: 'bg-red-500/15 text-red-400 border-red-500/30',
  high: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  medium: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30',
  low: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
};
