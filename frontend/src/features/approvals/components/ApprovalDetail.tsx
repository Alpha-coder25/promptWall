import { useState } from 'react';
import { Check, X, ShieldAlert, Clock, FileSignature } from 'lucide-react';
import Card from '@/components/ui/Card';
import Button from '@/components/ui/Button';
import type { ApprovalRequest } from '@/types/approvals';
import { ApprovalChip, ExecutionChip } from './StatusChip';
import { riskTheme } from '../lib/statusTheme';
import { formatRelative } from '../lib/time';

interface Props {
  approval: ApprovalRequest;
  onApprove: (id: string, note: string) => void;
  onReject: (id: string, note: string) => void;
}

export default function ApprovalDetail({ approval, onApprove, onReject }: Props) {
  const [note, setNote] = useState('');
  const actionable = approval.approvalStatus === 'pending';

  return (
    <Card
      title={approval.requestedAction}
      subtitle={`${approval.application} · ${approval.requestingAgent}`}
      action={
        <span className={`rounded-md border px-2 py-0.5 text-[11px] uppercase ${riskTheme[approval.riskLevel]}`}>
          risk {approval.riskScore} · {approval.riskLevel}
        </span>
      }
    >
      <div className="space-y-4">
        {/* Status duo — MUST be separate */}
        <div className="grid grid-cols-1 gap-3 rounded-lg border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] p-3 sm:grid-cols-2">
          <div>
            <p className="mb-1 text-[10px] uppercase tracking-wider text-slate-500">Approval status</p>
            <ApprovalChip status={approval.approvalStatus} />
            {approval.approvedBy && (
              <p className="mt-1 text-[11px] text-slate-400">by {approval.approvedBy} · {formatRelative(approval.approvedAt!)}</p>
            )}
          </div>
          <div>
            <p className="mb-1 text-[10px] uppercase tracking-wider text-slate-500">Execution status</p>
            <ExecutionChip status={approval.executionStatus} />
            {approval.executionResult && (
              <p className="mt-1 text-[11px] text-slate-400">{approval.executionResult}</p>
            )}
          </div>
        </div>

        {/* Reason */}
        <div>
          <p className="mb-1 flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-500">
            <ShieldAlert size={11} /> Approval reason
          </p>
          <p className="rounded-md bg-black/30 p-2 text-xs text-slate-300">{approval.reason}</p>
        </div>

        {/* Triggered policy */}
        <div>
          <p className="mb-1 text-[11px] uppercase tracking-wider text-slate-500">Triggered policy</p>
          <div className="flex items-center gap-2 rounded-md border border-[hsl(var(--border))] p-2 text-xs">
            <FileSignature size={13} className="text-cyan-400" />
            <span>{approval.triggeredPolicy.name}</span>
            <span className="ml-auto font-mono text-[10px] text-slate-500">{approval.triggeredPolicy.id}</span>
          </div>
        </div>

        {/* Arguments */}
        <div>
          <p className="mb-1 text-[11px] uppercase tracking-wider text-slate-500">Arguments</p>
          <pre className="overflow-x-auto rounded-md bg-black/40 p-2 font-mono text-[11px] text-slate-300">
{JSON.stringify(approval.args, null, 2)}
          </pre>
        </div>

        {/* Expiry */}
        <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
          <Clock size={11} /> expires {formatRelative(approval.expiresAt)}
        </div>

        {/* Decision actions */}
        {actionable ? (
          <div className="space-y-2 rounded-lg border border-[hsl(var(--border))] p-3">
            <p className="text-[11px] uppercase tracking-wider text-slate-500">Decision note (optional)</p>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              rows={2}
              placeholder="Reason for your decision..."
              className="w-full rounded-md border border-[hsl(var(--border))] bg-[hsl(var(--surface-2))] px-2 py-1.5 text-xs"
            />
            <div className="flex gap-2">
              <Button
                size="sm"
                icon={<Check size={13} />}
                onClick={() => { onApprove(approval.id, note); setNote(''); }}
              >
                Approve
              </Button>
              <Button
                size="sm"
                variant="outline"
                icon={<X size={13} />}
                onClick={() => { onReject(approval.id, note); setNote(''); }}
                className="!text-red-400 !border-red-500/40 hover:!bg-red-500/10"
              >
                Reject
              </Button>
            </div>
          </div>
        ) : (
          <div className="rounded-lg border border-[hsl(var(--border))] p-3 text-xs">
            <p className="text-slate-500">Decision</p>
            <p className="text-slate-300 capitalize">{approval.approvalStatus}{approval.decisionNote ? ` — “${approval.decisionNote}”` : ''}</p>
          </div>
        )}
      </div>
    </Card>
  );
}
