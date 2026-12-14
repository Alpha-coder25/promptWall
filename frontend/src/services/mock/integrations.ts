import type { IntegrationsBundle, TestConnectionResult } from '@/types/integrations';

export const integrations: IntegrationsBundle = {
  openaiEndpoints: [
    {
      id: 'oe_main',
      name: 'Custos Gateway',
      path: '/v1/chat/completions',
      version: 'v1',
      authMethod: 'bearer',
      status: 'connected',
      requestCount24h: 1_248_300,
    },
    {
      id: 'oe_embeddings',
      name: 'Custos Embeddings',
      path: '/v1/embeddings',
      version: 'v1',
      authMethod: 'bearer',
      status: 'connected',
      requestCount24h: 84_112,
    },
  ],
  llmProviders: [
    {
      id: 'llm_openai',
      provider: 'openai',
      model: 'gpt-4o-mini',
      baseUrl: 'https://api.openai.com/v1',
      status: 'connected',
      health: 'healthy',
      latencyMs: 210,
      lastCheckedAt: new Date(Date.now() - 60_000).toISOString(),
      credentials: [
        { id: 'cred_openai_primary', label: 'OpenAI Primary', maskedValue: 'sk-••••••••••••7f2a', createdAt: '2024-11-01T00:00:00Z', lastRotatedAt: '2025-01-05T00:00:00Z', expiresAt: '2025-07-05T00:00:00Z', scopes: ['chat', 'embeddings'] },
        { id: 'cred_openai_backup', label: 'OpenAI Backup', maskedValue: 'sk-••••••••••••1b9c', createdAt: '2024-12-01T00:00:00Z', scopes: ['chat'] },
      ],
    },
    {
      id: 'llm_anthropic',
      provider: 'anthropic',
      model: 'claude-3.5-sonnet',
      baseUrl: 'https://api.anthropic.com/v1',
      status: 'connected',
      health: 'healthy',
      latencyMs: 320,
      lastCheckedAt: new Date(Date.now() - 120_000).toISOString(),
      credentials: [
        { id: 'cred_anthropic', label: 'Anthropic Prod', maskedValue: 'sk-ant-••••••••••aa12', createdAt: '2024-10-20T00:00:00Z', scopes: ['messages'] },
      ],
    },
    {
      id: 'llm_azure',
      provider: 'azure-openai',
      model: 'gpt-4o',
      baseUrl: 'https://custos.local.openai.azure.com/',
      status: 'error',
      health: 'down',
      lastCheckedAt: new Date(Date.now() - 5 * 60_000).toISOString(),
      credentials: [
        { id: 'cred_azure', label: 'Azure Key', maskedValue: 'az-••••••••••••9c43', createdAt: '2024-09-10T00:00:00Z', expiresAt: '2024-12-31T00:00:00Z', scopes: ['chat'] },
      ],
    },
  ],
  mcp: [
    {
      id: 'mcp_filesystem',
      name: 'Filesystem MCP',
      transport: 'stdio',
      endpoint: 'mcp://local/filesystem',
      tools: ['read_file', 'list_directory', 'search_files'],
      status: 'connected',
      health: 'healthy',
      lastHandshakeAt: new Date(Date.now() - 30_000).toISOString(),
    },
    {
      id: 'mcp_github',
      name: 'GitHub MCP',
      transport: 'sse',
      endpoint: 'https://mcp.custos.local/github',
      tools: ['search_repos', 'create_pr', 'list_issues'],
      status: 'connected',
      health: 'degraded',
      lastHandshakeAt: new Date(Date.now() - 4 * 60_000).toISOString(),
    },
    {
      id: 'mcp_db',
      name: 'Database MCP',
      transport: 'http',
      endpoint: 'https://mcp.custos.local/db',
      tools: ['query', 'describe'],
      status: 'disconnected',
      health: 'unknown',
    },
  ],
  webhooks: [
    {
      id: 'wh_security',
      name: 'Security Alerts',
      url: 'https://hooks.custos.local/security',
      events: ['threat.detected', 'policy.blocked', 'approval.rejected'],
      secretMasked: 'whsec_••••••••••••c421',
      status: 'connected',
      lastDeliveryAt: new Date(Date.now() - 3 * 60_000).toISOString(),
      successRate: 0.998,
    },
    {
      id: 'wh_approvals',
      name: 'Approval Queue',
      url: 'https://hooks.custos.local/approvals',
      events: ['approval.created', 'approval.expired'],
      secretMasked: 'whsec_••••••••••••a9e0',
      status: 'connected',
      lastDeliveryAt: new Date(Date.now() - 8 * 60_000).toISOString(),
      successRate: 0.994,
    },
    {
      id: 'wh_audit',
      name: 'Audit Stream',
      url: 'https://hooks.custos.local/audit',
      events: ['audit.record.created'],
      secretMasked: 'whsec_••••••••••••3b77',
      status: 'error',
      lastDeliveryAt: new Date(Date.now() - 45 * 60_000).toISOString(),
      successRate: 0.912,
    },
  ],
};

/** Simulated connectivity test. */
export const simulateTestConnection = async (id: string): Promise<TestConnectionResult> => {
  await new Promise((r) => setTimeout(r, 600 + Math.random() * 400));
  const failIds = ['llm_azure', 'wh_audit'];
  const ok = !failIds.includes(id);
  const latencyMs = 80 + Math.floor(Math.random() * 300);
  return {
    ok,
    latencyMs,
    message: ok ? 'Connection successful' : 'Connection refused — verify endpoint & credentials',
    testedAt: new Date().toISOString(),
  };
};
