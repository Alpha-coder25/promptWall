export type TrustLevel = 'trusted' | 'untrusted' | 'external';
export type ContentRole = 'system' | 'user' | 'assistant' | 'tool' | 'external';
export type ProvenanceSource =
  | 'system-prompt'
  | 'rag-knowledge-base'
  | 'verified-partner-api'
  | 'user-message'
  | 'uploaded-document'
  | 'web-scrape'
  | 'tool-response'
  | 'conversation-history';

/** Provenance is REQUIRED before trusting — enforced by type. */
export interface Provenance {
  source: ProvenanceSource;
  sourceId: string;            // e.g. kb_doc_42, partner_id
  verified: boolean;
  verifiedBy?: string;         // e.g. "Custos provenance engine"
  fetchedAt: string;
  signatureHash?: string;
}

export interface ContextSegment {
  id: string;
  role: ContentRole;
  trust: TrustLevel;
  label: string;
  content: string;
  tokens: number;
  provenance?: Provenance;     // undefined => NOT trusted
  riskContribution: number;    // 0-100
}

export interface ConversationTurn {
  id: string;
  turn: number;
  role: 'user' | 'assistant' | 'system';
  preview: string;
  tokens: number;
  trusted: boolean;
  riskContribution: number;
}

export interface ToolInvocation {
  id: string;
  toolName: string;
  args: string;
  returnedTrust: TrustLevel;
  latencyMs: number;
  outcome: 'success' | 'error' | 'blocked';
}

export interface ContextRiskFactor {
  id: string;
  factor: string;
  weight: number;              // 0-100
  detail: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
}

export interface ContextAnalysis {
  requestId: string;
  application: string;
  agent: string;
  model: string;
  overallTrustScore: number;   // 0-100 (100 = fully trusted)
  overallRisk: 'critical' | 'high' | 'medium' | 'low';
  segments: ContextSegment[];
  conversation: ConversationTurn[];
  tools: ToolInvocation[];
  riskFactors: ContextRiskFactor[];
}