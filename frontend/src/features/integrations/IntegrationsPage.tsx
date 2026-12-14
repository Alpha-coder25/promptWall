import { Plug } from 'lucide-react';
import OpenAIEndpoints from './components/OpenAIEndpoints';
import LLMProviders from './components/LLMProviders';
import MCPIntegrations from './components/MCPIntegrations';
import Webhooks from './components/Webhooks';
import IntegrationHealth from './components/IntegrationHealth';
import { integrations } from '@/services/mock/integrations';

export default function IntegrationsPage() {
  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center gap-2">
          <Plug size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Integrations</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))]">
          Provider configuration, MCP servers, webhooks, and connectivity
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <OpenAIEndpoints endpoints={integrations.openaiEndpoints} />
        <IntegrationHealth data={integrations} />
      </div>

      <LLMProviders providers={integrations.llmProviders} />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <MCPIntegrations items={integrations.mcp} />
        <Webhooks items={integrations.webhooks} />
      </div>
    </div>
  );
}
