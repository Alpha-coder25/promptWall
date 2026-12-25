import { RefreshCw } from 'lucide-react';
import { useFetch } from '@/lib/useFetch';

export default function ToolSecurityPage() {
  const { data: defs, loading: l1, error: e1, reload: r1 } = useFetch<any>('/admin/tool-definitions');
  const { data: findings, loading: l2, error: e2, reload: r2 } = useFetch<any>('/admin/tool-findings');
  const definitions = defs?.definitions || [];
  const list = findings?.findings || [];
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Tool & Action Security</h1>
        <button onClick={() => { r1(); r2(); }} className="flex items-center gap-1 text-sm text-slate-400 hover:text-white">
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      {(l1 || l2) && <div className="text-slate-400">Loading...</div>}
      {(e1 || e2) && <div className="text-red-400">{e1 || e2}</div>}
      <h2 className="text-lg font-semibold">Tool definitions</h2>
      <div className="space-y-2">
        {definitions.map((d: any) => (
          <div key={d.id} className="rounded border border-slate-800 p-3 text-xs flex justify-between">
            <span className="font-mono text-cyan-400">{d.tool_name}</span>
            <span>{d.status}</span>
            <span className="text-slate-500">{d.description || ''}</span>
          </div>
        ))}
      </div>
      <h2 className="text-lg font-semibold">Findings</h2>
      <div className="space-y-2">
        {list.map((f: any) => (
          <div key={f.id} className="rounded border border-slate-800 p-3 text-xs">
            <span className="text-red-400">{f.severity}</span> {f.kind} — {f.message}
          </div>
        ))}
        {list.length === 0 && <div className="text-slate-500 text-xs">No findings.</div>}
      </div>
    </div>
  );
}