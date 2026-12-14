import type { EnforcementDecision } from '@/types/live-monitor';

const tones: Record<EnforcementDecision, string> = {
  Allow: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  Block: 'bg-red-500/15 text-red-400 border-red-500/30',
  Redact: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30',
  Escalate: 'bg-purple-500/15 text-purple-400 border-purple-500/30',
  Review: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30',
};

export default function DecisionBadge({ decision }: { decision: EnforcementDecision }) {
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${tones[decision]}`}>
      {decision}
    </span>
  );
}