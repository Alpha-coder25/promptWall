import type { ConnectionStatus, HealthStatus } from '@/types/integrations';

export const connectionTheme: Record<ConnectionStatus, string> = {
  connected: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  disconnected: 'bg-slate-500/10 text-slate-400 border-slate-500/30',
  error: 'bg-red-500/10 text-red-400 border-red-500/30',
  pending: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
};

export const healthTheme: Record<HealthStatus, string> = {
  healthy: 'text-emerald-400',
  degraded: 'text-yellow-400',
  down: 'text-red-400',
  unknown: 'text-slate-400',
};

export const providerLabel: Record<string, string> = {
  openai: 'OpenAI',
  anthropic: 'Anthropic',
  'azure-openai': 'Azure OpenAI',
  bedrock: 'AWS Bedrock',
  custom: 'Custom',
};
