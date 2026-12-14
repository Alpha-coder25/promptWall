import type { AuditLog, AuditAction, AuditActor, AuditDecision } from '@/types/audit-logs';

/* Simple deterministic-ish hash for mock only. */
const hash = (s: string): string => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(16).padStart(8, '0');
};
const full = (h: string) => `sha256:${h}${hash(h + h)}${hash(h)}${hash(h + 'x')}`;

const actions: AuditAction[] = [
  'request.allowed', 'request.blocked', 'request.redacted', 'request.escalated',
  'policy.published', 'policy.rolled_back', 'approval.approved', 'approval.rejected',
  'tool.authorized', 'tool.denied', 'config.updated',
];
const decisions: AuditDecision[] = ['Allow', 'Block', 'Redact', 'Escalate', 'Review'];
const actors: { name: string; type: AuditActor }[] = [
  { name: 'analyst@custos.local', type: 'user' },
  { name: 'secops@custos.local', type: 'user' },
  { name: 'agent-alpha', type: 'agent' },
  { name: 'agent-beta', type: 'agent' },
  { name: 'policy-engine', type: 'policy' },
  { name: 'system', type: 'system' },
];
const apps = ['Support Copilot', 'Sales Assistant', 'HR Chatbot', 'FinOps Agent', 'Code Reviewer'];
const pick = <T,>(a: readonly T[]) => a[Math.floor(Math.random() * a.length)];

/** Build a chain where each record's prevHash links to prior's currentHash. */
let prev = full('genesis');
const records: AuditLog[] = Array.from({ length: 120 }, (_, i) => {
  const actor = pick(actors);
  const action = pick(actions);
  const decision = pick(decisions);
  const payload = `${i}|${actor.name}|${action}|${decision}|${prev}`;
  const currentHash = full(hash(payload));
  const rec: AuditLog = {
    id: `evt_${(100000 + i).toString(36)}`,
    actor: actor.name,
    actorType: actor.type,
    application: pick(apps),
    action,
    decision,
    policyVersion: `v${1 + Math.floor(Math.random() * 5)}`,
    timestamp: new Date(Date.now() - i * 90_000).toISOString(),
    prevHash: prev,
    currentHash,
    integrity: 'verified',
    metadata: {
      requestId: `req_${Math.random().toString(36).slice(2, 8)}`,
      region: pick(['us-east-1', 'eu-west-1', 'ap-south-1']),
      sourceIp: `10.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}`,
    },
  };
  prev = currentHash;
  return rec;
}).sort((a, b) => (a.timestamp < b.timestamp ? 1 : -1));

/** Deliberately break one record to demo integrity detection. */
if (records.length > 5) {
  const target = records[5];
  target.currentHash = full('tampered');
  target.integrity = 'broken';
}
if (records.length > 3) {
  records[3].integrity = 'unverified';
}

export const auditLogs: AuditLog[] = records;
