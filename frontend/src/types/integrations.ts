export type IntegrationCategory = 'llm' | 'mcp' | 'webhook' | 'endpoint';
export type ConnectionStatus = 'connected' | 'disconnected' | 'error' | 'pending';
export type HealthStatus = 'healthy' | 'degraded' | 'down' | 'unknown';

export interface ApiCredential {
  id: string;
  label: string;
  maskedValue: string;   // e.g. sk-••••••abcd
  createdAt: string;
  lastRotatedAt?: string;
  expiresAt?: string;
  scopes: string[];
}

export interface LLMProvider {
  id: string;
  provider: 'openai' | 'anthropic' | 'azure-openai' | 'bedrock' | 'custom';
  model: string;
  baseUrl: string;
  credentials: ApiCredential[];
  status: ConnectionStatus;
  health: HealthStatus;
  latencyMs?: number;
  lastCheckedAt?: string;
}

export interface OpenAIEndpoint {
  id: string;
  name: string;
  path: string;                // e.g. /v1/chat/completions
  version: string;
  authMethod: 'bearer' | 'api-key' | 'oauth';
  status: ConnectionStatus;
  requestCount24h: number;
}

export interface MCPIntegration {
  id: string;
  name: string;
  transport: 'stdio' | 'sse' | 'http';
  endpoint: string;
  tools: string[];
  status: ConnectionStatus;
  health: HealthStatus;
  lastHandshakeAt?: string;
}

export interface WebhookIntegration {
  id: string;
  name: string;
  url: string;
  events: string[];
  secretMasked: string;
  status: ConnectionStatus;
  lastDeliveryAt?: string;
  successRate: number;          // 0-1
}

export interface IntegrationsBundle {
  openaiEndpoints: OpenAIEndpoint[];
  llmProviders: LLMProvider[];
  mcp: MCPIntegration[];
  webhooks: WebhookIntegration[];
}

export interface TestConnectionResult {
  ok: boolean;
  latencyMs: number;
  message: string;
  testedAt: string;
}
