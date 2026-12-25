import { RefreshCw } from 'lucide-react';
import { useFetch } from '@/lib/useFetch';

export default function IntegrationsPage() {
  const { data, loading, error, reload } = useFetch<any>('/admin/tool-servers');
  const servers = data?.servers || [];
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Integrations</h1>
        <button onClick={reload} className="flex items-center gap-1 text-sm text-slate-400 hover:text-white">
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      {loading && <div className="text-slate-400">Loading...</div>}
      {error && <div className="text-red-400">{error}</div>}
      <div className="space-y-2">
        {servers.map((s: any) => (
          <div key={s.id} className="rounded border border-slate-800 p-3 text-xs flex justify-between">
            <span className="font-mono text-cyan-400">{s.name}</span>
            <span>{s.transport}</span>
            <span className="text-slate-500">{s.base_url}</span>
          </div>
        ))}
        {servers.length === 0 && <div className="text-slate-500 text-xs">No tool servers.</div>}
      </div>
    </div>
  );
}