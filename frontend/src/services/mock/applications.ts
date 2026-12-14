import type { Application } from '@/types/applications';

const days = 14;
const dates = Array.from({ length: days }, (_, i) =>
  new Date(Date.now() - (days - 1 - i) * 86_400_000).toISOString().slice(0, 10),
);

const activity = (base: number) =>
  dates.map((date, i) => ({
    date,
    requests: base + Math.round(Math.sin(i / 2) * base * 0.15) + Math.round(Math.random() * base * 0.05),
    blocked: Math.round((base * 0.01) + Math.random() * base * 0.005),
  }));

export const applications: Application[] = [
  {
    id: 'app_support_copilot',
    name: 'Support Copilot',
    description: 'Customer-facing support assistant answering product/policy questions.',
    environment: 'production',
    apiEndpoint: 'https://api.custos.local/v1/apps/support-copilot',
    health: 'healthy',
    uptimePct: 99.98,
    latencyMs: 210,
    errorRatePct: 0.2,
    securityProfile: {
      id: 'sp_standard',
      name: 'Standard Shield',
      description: 'Baseline protections for customer-facing agents.',
      riskTier: 'high',
      controls: ['prompt-injection-shield', 'pii-redaction', 'external-url-guard', 'rate-limit'],
    },
    agents: [
      { id: 'ag_alpha', name: 'agent-alpha', role: 'primary responder', identityIssuer: 'spiffe://custos.local/agents/alpha', identityHash: 'sha256:8f3a…c21e', createdAt: '2024-11-10T08:00:00Z' },
      { id: 'ag_alpha_ro', name: 'agent-alpha-readonly', role: 'fallback', identityIssuer: 'spiffe://custos.local/agents/alpha-ro', identityHash: 'sha256:11bc…9e02', createdAt: '2024-11-10T08:00:00Z' },
    ],
    assignedPolicies: [
      { id: 'pol_inject_shield', name: 'Prompt Injection Shield', version: 'v4', status: 'published' },
      { id: 'pol_pii_redact', name: 'PII Redaction', version: 'v7', status: 'published' },
      { id: 'pol_exfil_guard', name: 'Data Exfiltration Guard', version: 'v3', status: 'published' },
    ],
    activity: activity(40000),
    createdAt: '2024-10-01T00:00:00Z',
    lastSeenAt: new Date(Date.now() - 30_000).toISOString(),
  },
  {
    id: 'app_sales_assistant',
    name: 'Sales Assistant',
    description: 'Internal sales enablement assistant with CRM lookups.',
    environment: 'production',
    apiEndpoint: 'https://api.custos.local/v1/apps/sales-assistant',
    health: 'healthy',
    uptimePct: 99.91,
    latencyMs: 260,
    errorRatePct: 0.4,
    securityProfile: {
      id: 'sp_internal',
      name: 'Internal Trusted',
      description: 'Internal-facing agents with moderate trust.',
      riskTier: 'medium',
      controls: ['pii-redaction', 'rate-limit'],
    },
    agents: [
      { id: 'ag_beta', name: 'agent-beta', role: 'CRM assistant', identityIssuer: 'spiffe://custos.local/agents/beta', identityHash: 'sha256:44de…01ab', createdAt: '2024-11-15T10:00:00Z' },
    ],
    assignedPolicies: [
      { id: 'pol_pii_redact', name: 'PII Redaction', version: 'v7', status: 'published' },
      { id: 'pol_high_risk_review', name: 'High-Risk Human Review', version: 'v1', status: 'draft' },
    ],
    activity: activity(36000),
    createdAt: '2024-10-05T00:00:00Z',
    lastSeenAt: new Date(Date.now() - 12_000).toISOString(),
  },
  {
    id: 'app_hr_chatbot',
    name: 'HR Chatbot',
    description: 'HR assistant — handles sensitive employee information.',
    environment: 'production',
    apiEndpoint: 'https://api.custos.local/v1/apps/hr-chatbot',
    health: 'degraded',
    uptimePct: 98.2,
    latencyMs: 720,
    errorRatePct: 2.1,
    securityProfile: {
      id: 'sp_sensitive',
      name: 'Sensitive Data',
      description: 'Strict profile for HR/financial workloads.',
      riskTier: 'critical',
      controls: ['prompt-injection-shield', 'pii-redaction', 'data-exfil-guard', 'sensitive-file-guard', 'strict-rate-limit'],
    },
    agents: [
      { id: 'ag_hr', name: 'agent-hr', role: 'HR responder', identityIssuer: 'spiffe://custos.local/agents/hr', identityHash: 'sha256:77ff…bb12', createdAt: '2024-09-20T08:00:00Z' },
    ],
    assignedPolicies: [
      { id: 'pol_inject_shield', name: 'Prompt Injection Shield', version: 'v4', status: 'published' },
      { id: 'pol_pii_redact', name: 'PII Redaction', version: 'v7', status: 'published' },
      { id: 'pol_sensitive_files', name: 'Sensitive File Access', version: 'v1', status: 'published' },
    ],
    activity: activity(15000),
    createdAt: '2024-09-20T00:00:00Z',
    lastSeenAt: new Date(Date.now() - 90_000).toISOString(),
  },
  {
    id: 'app_finops',
    name: 'FinOps Agent',
    description: 'Automates invoice retrieval and reconciliation.',
    environment: 'production',
    apiEndpoint: 'https://api.custos.local/v1/apps/finops',
    health: 'healthy',
    uptimePct: 99.99,
    latencyMs: 180,
    errorRatePct: 0.1,
    securityProfile: {
      id: 'sp_internal',
      name: 'Internal Trusted',
      description: 'Internal-facing agents with moderate trust.',
      riskTier: 'medium',
      controls: ['pii-redaction', 'rate-limit', 'external-url-guard'],
    },
    agents: [
      { id: 'ag_delta', name: 'agent-delta', role: 'finance ops', identityIssuer: 'spiffe://custos.local/agents/delta', identityHash: 'sha256:cc11…de34', createdAt: '2024-12-01T09:00:00Z' },
    ],
    assignedPolicies: [
      { id: 'pol_allow_partner', name: 'Trusted Partner Allow', version: 'v2', status: 'published' },
    ],
    activity: activity(22000),
    createdAt: '2024-12-01T00:00:00Z',
    lastSeenAt: new Date(Date.now() - 5_000).toISOString(),
  },
  {
    id: 'app_code_reviewer',
    name: 'Code Reviewer',
    description: 'Reviews pull requests with sandboxed shell + lint execution.',
    environment: 'staging',
    apiEndpoint: 'https://api.custos.local/v1/apps/code-reviewer',
    health: 'down',
    uptimePct: 91.4,
    latencyMs: 0,
    errorRatePct: 18.3,
    securityProfile: {
      id: 'sp_sandbox',
      name: 'Sandboxed Exec',
      description: 'Allows controlled shell/code execution within sandbox.',
      riskTier: 'critical',
      controls: ['shell-guard', 'sandbox-only', 'path-allowlist'],
    },
    agents: [
      { id: 'ag_gamma', name: 'agent-gamma', role: 'PR reviewer', identityIssuer: 'spiffe://custos.local/agents/gamma', identityHash: 'sha256:55aa…77bc', createdAt: '2024-11-25T14:00:00Z' },
    ],
    assignedPolicies: [
      { id: 'pol_shell_guard', name: 'Shell Command Guard', version: 'v2', status: 'published' },
    ],
    activity: activity(8000),
    createdAt: '2024-11-25T00:00:00Z',
    lastSeenAt: new Date(Date.now() - 15 * 60 * 1000).toISOString(),
  },
];
