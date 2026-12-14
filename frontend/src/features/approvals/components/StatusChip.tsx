import { CheckCircle2, XCircle, Clock, Ban, Loader2, Rocket, AlertTriangle } from 'lucide-react';
import type { ApprovalStatus, ExecutionStatus } from '@/types/approvals';
import { approvalTheme, executionTheme, executionLabel } from '../lib/statusTheme';

export function ApprovalChip({ status }: { status: ApprovalStatus }) {
  const icon =
    status === 'approved' ? <CheckCircle2 size={11} /> :
    status === 'rejected' ? <XCircle size={11} /> :
    status === 'expired' ? <Ban size={11} /> :
    <Clock size={11} />;
  return (
    <span className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${approvalTheme[status]}`}>
      {icon} {status}
    </span>
  );
}

export function ExecutionChip({ status }: { status: ExecutionStatus }) {
  const icon =
    status === 'succeeded' ? <CheckCircle2 size={11} /> :
    status === 'failed' ? <AlertTriangle size={11} /> :
    status === 'aborted' ? <XCircle size={11} /> :
    status === 'executing' ? <Loader2 size={11} className="animate-spin" /> :
    status === 'queued' ? <Rocket size={11} /> :
    <Clock size={11} />;
  return (
    <span className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium ${executionTheme[status]}`}>
      {icon} {executionLabel[status]}
    </span>
  );
}
