export type ApprovalStatus = 'pending' | 'approved' | 'rejected' | 'expired';
export type ExecutionStatus =
  | 'not-started'     // waiting on approval
  | 'queued'          // approved, waiting execution slot
  | 'executing'
  | 'succeeded'
  | 'failed'
  | 'aborted';

export type RiskLevel = 'critical' | 'high' | 'medium' | 'low';

export interface ApprovalRequest {
  id: string;
  requestingAgent: string;
  application: string;
  requestedAction: string;       // e.g., "email.send", "db.query"
  args: Record<string, string>;
  riskScore: number;             // 0-100
  riskLevel: RiskLevel;
  triggeredPolicy: { id: string; name: string };
  reason: string;
  createdAt: string;
  expiresAt: string;

  /** Human authorization outcome. */
  approvalStatus: ApprovalStatus;
  approvedBy?: string;
  approvedAt?: string;
  decisionNote?: string;

  /** Execution outcome — SEPARATE from approval. */
  executionStatus: ExecutionStatus;
  executedAt?: string;
  executionResult?: string;      // success message or error
}

export interface DecisionHistoryItem {
  id: string;
  approvalId: string;
  action: 'approved' | 'rejected' | 'expired';
  actor: string;
  at: string;
  note?: string;
  executionStatusAtDecision: ExecutionStatus;
}
