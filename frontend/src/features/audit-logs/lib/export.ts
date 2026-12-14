import type { AuditLog } from '@/types/audit-logs';

const csvEscape = (v: string) => `"${v.replace(/"/g, '""')}"`;

export const exportCsv = (logs: AuditLog[], filename = 'audit-logs.csv') => {
  const headers = [
    'id', 'timestamp', 'actor', 'actorType', 'application',
    'action', 'decision', 'policyVersion', 'integrity',
    'prevHash', 'currentHash',
  ];
  const rows = [headers.join(',')];
  for (const l of logs) {
    rows.push([
      l.id, l.timestamp, l.actor, l.actorType, l.application,
      l.action, l.decision, l.policyVersion, l.integrity,
      l.prevHash, l.currentHash,
    ].map(csvEscape).join(','));
  }
  const blob = new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
};
