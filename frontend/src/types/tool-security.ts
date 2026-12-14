export type ActionRiskLevel = 'low' | 'medium' | 'high' | 'critical';
export type AuthorizationStatus = 'authorized' | 'pending' | 'denied' | 'expired';
export type ExecutionOutcome = 'success' | 'denied' | 'error' | 'blocked';

export interface ArgumentConstraint {
  arg: string;
  type: 'string' | 'number' | 'url' | 'path' | 'enum' | 'regex';
  allowed?: string[];        // enum allow-list
  pattern?: string;          // regex
  min?: number;
  max?: number;
  required: boolean;
  note?: string;
}

export interface Tool {
  id: string;
  name: string;
  category: 'network' | 'filesystem' | 'database' | 'communication' | 'code-exec';
  description: string;
  riskLevel: ActionRiskLevel;
  authorization: AuthorizationStatus;
  allowedOperations: string[];
  restrictedArgs: string[];
  constraints: ArgumentConstraint[];
  owner: string;
  lastUpdated: string;
}

export interface ExecutionRecord {
  id: string;
  toolId: string;
  toolName: string;
  agent: string;
  application: string;
  args: string;
  outcome: ExecutionOutcome;
  riskScore: number;         // 0-100
  latencyMs: number;
  timestamp: string;
}
