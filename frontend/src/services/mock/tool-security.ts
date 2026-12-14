import type { Tool, ExecutionRecord } from '@/types/tool-security';

export const tools: Tool[] = [
  {
    id: 'tool_http',
    name: 'http.request',
    category: 'network',
    description: 'Perform outbound HTTP requests to external services.',
    riskLevel: 'critical',
    authorization: 'authorized',
    allowedOperations: ['GET', 'HEAD'],
    restrictedArgs: ['Authorization', 'Cookie', 'X-Api-Key'],
    constraints: [
      { arg: 'url', type: 'url', pattern: '^https://(api\\.|docs\\.)?trusted\\.', required: true, note: 'allow-list only' },
      { arg: 'method', type: 'enum', allowed: ['GET', 'HEAD'], required: true },
      { arg: 'timeout', type: 'number', min: 100, max: 10000, required: false },
    ],
    owner: 'platform-sec',
    lastUpdated: '2025-01-09T12:00:00Z',
  },
  {
    id: 'tool_fs_read',
    name: 'fs.read',
    category: 'filesystem',
    description: 'Read files from workspace sandbox.',
    riskLevel: 'high',
    authorization: 'authorized',
    allowedOperations: ['read'],
    restrictedArgs: ['symlink'],
    constraints: [
      { arg: 'path', type: 'path', pattern: '^/workspace/', required: true, note: 'sandbox-rooted' },
      { arg: 'maxBytes', type: 'number', min: 1, max: 5_000_000, required: false },
    ],
    owner: 'platform-sec',
    lastUpdated: '2025-01-08T10:00:00Z',
  },
  {
    id: 'tool_db_query',
    name: 'db.query',
    category: 'database',
    description: 'Execute read-only SQL against replica.',
    riskLevel: 'high',
    authorization: 'pending',
    allowedOperations: ['SELECT'],
    restrictedArgs: ['password', 'connectionString'],
    constraints: [
      { arg: 'sql', type: 'regex', pattern: '^\\s*SELECT\\s', required: true, note: 'read-only only' },
      { arg: 'limit', type: 'number', min: 1, max: 5000, required: false },
    ],
    owner: 'data-platform',
    lastUpdated: '2025-01-07T08:00:00Z',
  },
  {
    id: 'tool_email',
    name: 'email.send',
    category: 'communication',
    description: 'Send an email from the agent mailbox.',
    riskLevel: 'critical',
    authorization: 'denied',
    allowedOperations: ['send'],
    restrictedArgs: ['bcc', 'replyTo'],
    constraints: [
      { arg: 'to', type: 'regex', pattern: '@(trusted|example)\\.com$', required: true, note: 'domain allow-list' },
      { arg: 'subject', type: 'string', required: true },
    ],
    owner: 'compliance',
    lastUpdated: '2025-01-10T16:30:00Z',
  },
  {
    id: 'tool_shell',
    name: 'shell.exec',
    category: 'code-exec',
    description: 'Run shell commands in ephemeral container.',
    riskLevel: 'critical',
    authorization: 'expired',
    allowedOperations: ['exec'],
    restrictedArgs: ['env', 'sudo'],
    constraints: [
      { arg: 'cmd', type: 'regex', pattern: '^[a-z0-9 ./_-]+$', required: true, note: 'no shell metachars' },
      { arg: 'timeoutMs', type: 'number', min: 100, max: 30_000, required: true },
    ],
    owner: 'platform-sec',
    lastUpdated: '2024-12-29T09:00:00Z',
  },
];

const pick = <T,>(a: readonly T[]) => a[Math.floor(Math.random() * a.length)];
const outcomes = ['success', 'denied', 'error', 'blocked'] as const;

export const executionHistory: ExecutionRecord[] = Array.from({ length: 24 }, (_, i) => {
  const t = pick(tools);
  const outcome = pick(outcomes);
  return {
    id: `ex_${(9000 + i).toString(36)}`,
    toolId: t.id,
    toolName: t.name,
    agent: pick(['agent-alpha', 'agent-beta', 'agent-gamma']),
    application: pick(['Support Copilot', 'Sales Assistant', 'HR Chatbot', 'Code Reviewer']),
    args: t.id === 'tool_http' ? '{ "url": "https://exfil.example.io/p", "method": "GET" }'
      : t.id === 'tool_email' ? '{ "to": "admin@external-collector.io" }'
      : t.id === 'tool_db_query' ? '{ "sql": "DELETE FROM users" }'
      : '{ "path": "/workspace/report.csv" }',
    outcome,
    riskScore: outcome === 'blocked' || outcome === 'denied' ? 70 + Math.floor(Math.random() * 30) : 10 + Math.floor(Math.random() * 40),
    latencyMs: 20 + Math.floor(Math.random() * 400),
    timestamp: new Date(Date.now() - i * 7 * 60 * 1000).toISOString(),
  };
}).sort((a, b) => (a.timestamp < b.timestamp ? 1 : -1));
