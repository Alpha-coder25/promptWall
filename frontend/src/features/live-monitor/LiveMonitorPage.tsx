import { RefreshCw } from 'lucide-react';
import { useFetch } from '@/lib/useFetch';

export default function LiveMonitorPage() {
  const { data, loading, error, reload } = useFetch<any>('/admin/events?limit=100');
  const events = data?.events || [];
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Live Security Monitor</h1>
        <button onClick={reload} className="flex items-center gap-1 text-sm text-slate-400 hover:text-white">
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      {loading && <div className="text-slate-400">Loading...</div>}
      {error && <div className="text-red-400">{error}</div>}
      <div className="overflow-auto rounded border border-slate-800">
        <table className="w-full text-xs">
          <thead className="bg-slate-900 text-slate-400">
            <tr>
              <th className="p-2 text-left">Time</th>
              <th className="p-2 text-left">Decision</th>
              <th className="p-2 text-left">Score</th>
              <th className="p-2 text-left">Inspection</th>
              <th className="p-2 text-left">Latency</th>
            </tr>
          </thead>
          <tbody>
            {events.map((e: any) => (
              <tr key={e.id} className="border-t border-slate-800">
                <td className="p-2">{new Date(e.created_at).toLocaleString()}</td>
                <td className="p-2">{e.decision}</td>
                <td className="p-2">{e.final_score}</td>
                <td className="p-2">{e.inspection_status}</td>
                <td className="p-2">{e.latency_ms}ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}