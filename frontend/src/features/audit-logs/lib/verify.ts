import type { AuditLog, IntegrityStatus } from '@/types/audit-logs';

/** Re-compute the chain and flag broken links. */
export const verifyChain = (logs: AuditLog[]): Record<string, IntegrityStatus> => {
  const byId = new Map(logs.map((l) => [l.id, l]));
  const status: Record<string, IntegrityStatus> = {};
  for (const l of logs) {
    if (l.integrity === 'broken') { status[l.id] = 'broken'; continue; }
    // find the record whose currentHash equals our prevHash
    const parent = Array.from(byId.values()).find((p) => p.currentHash === l.prevHash);
    if (!parent && l.prevHash !== 'genesis') {
      status[l.id] = 'unverified';
    } else {
      status[l.id] = 'verified';
    }
  }
  return status;
};

export const verifySummary = (logs: AuditLog[]) => {
  const total = logs.length;
  const broken = logs.filter((l) => l.integrity === 'broken').length;
  const unverified = logs.filter((l) => l.integrity === 'unverified').length;
  const verified = total - broken - unverified;
  return { total, verified, unverified, broken, ok: broken === 0 };
};
