import { useMemo, useState } from 'react';
import { FileClock } from 'lucide-react';
import IntegrityBanner from './components/IntegrityBanner';
import AuditFilters from './components/AuditFilters';
import AuditTable from './components/AuditTable';
import { auditLogs } from '@/services/mock/audit-logs';
import { exportCsv } from './lib/export';
import type { AuditAction, AuditDecision, IntegrityStatus } from '@/types/audit-logs';

export default function AuditLogsPage() {
  const [query, setQuery] = useState('');
  const [decision, setDecision] = useState<AuditDecision | 'all'>('all');
  const [integrity, setIntegrity] = useState<IntegrityStatus | 'all'>('all');
  const [action, setAction] = useState<AuditAction | 'all'>('all');

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return auditLogs.filter((l) => {
      if (decision !== 'all' && l.decision !== decision) return false;
      if (integrity !== 'all' && l.integrity !== integrity) return false;
      if (action !== 'all' && l.action !== action) return false;
      if (!q) return true;
      return (
        l.id.toLowerCase().includes(q) ||
        l.actor.toLowerCase().includes(q) ||
        l.application.toLowerCase().includes(q) ||
        l.action.toLowerCase().includes(q)
      );
    });
  }, [query, decision, integrity, action]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <FileClock size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Audit Logs</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Structured, traceable event log with hash-chain integrity verification
          </p>
        </div>
      </div>

      <IntegrityBanner logs={auditLogs} />

      <AuditFilters
        query={query} onQuery={setQuery}
        decision={decision} onDecision={setDecision}
        integrity={integrity} onIntegrity={setIntegrity}
        action={action} onAction={setAction}
        onExport={() => exportCsv(filtered)}
        count={filtered.length}
      />

      <AuditTable logs={filtered} />
    </div>
  );
}
