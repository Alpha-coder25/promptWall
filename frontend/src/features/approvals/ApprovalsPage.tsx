import { useMemo, useState } from 'react';
import { CheckSquare } from 'lucide-react';
import PendingApprovals from './components/PendingApprovals';
import ApprovalDetail from './components/ApprovalDetail';
import DecisionHistory from './components/DecisionHistory';
import { approvals as seed, decisionHistory as seedHistory } from '@/services/mock/approvals';
import type { ApprovalRequest, DecisionHistoryItem } from '@/types/approvals';

export default function ApprovalsPage() {
  const [items, setItems] = useState<ApprovalRequest[]>(seed);
  const [history, setHistory] = useState<DecisionHistoryItem[]>(seedHistory);
  const [activeId, setActiveId] = useState<string>(seed[0].id);

  const active = useMemo(() => items.find((i) => i.id === activeId)!, [items, activeId]);

  const decide = (id: string, status: 'approved' | 'rejected', note: string) => {
    const target = items.find((i) => i.id === id);
    if (!target) return;
    const at = new Date().toISOString();

    setItems((prev) =>
      prev.map((i) =>
        i.id === id
          ? {
              ...i,
              approvalStatus: status,
              approvedBy: 'you@custos.local',
              approvedAt: at,
              decisionNote: note || undefined,
              // ⚠️ Approval ≠ Execution: approved → queued, rejected → aborted
              executionStatus: status === 'approved' ? 'queued' : 'aborted',
            }
          : i,
      ),
    );
    setHistory((prev) => [
      {
        id: `h_${Date.now()}`,
        approvalId: id,
        action: status,
        actor: 'you@custos.local',
        at,
        note: note || undefined,
        executionStatusAtDecision: 'not-started',
      },
      ...prev,
    ]);
  };

  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center gap-2">
          <CheckSquare size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Approval Center</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))]">
          Human authorization for sensitive AI actions — approval and execution tracked separately
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[340px_1fr]">
        <div className="space-y-4">
          <PendingApprovals items={items} activeId={activeId} onSelect={setActiveId} />
          <DecisionHistory items={history.slice(0, 6)} />
        </div>
        <ApprovalDetail
          approval={active}
          onApprove={(id, note) => decide(id, 'approved', note)}
          onReject={(id, note) => decide(id, 'rejected', note)}
        />
      </div>
    </div>
  );
}
