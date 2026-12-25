import { useState } from 'react';
import { CheckSquare, RefreshCw } from 'lucide-react';
import { useAuth } from '@/app/providers/AuthContext';
import { api, getCsrfToken } from '@/lib/api';
import { useFetch } from '@/lib/useFetch';

export default function ApprovalsPage() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useFetch<any>('/admin/approvals');
  const [busy, setBusy] = useState<string | null>(null);
  const [note, setNote] = useState('');

  const decide = async (id: string, decision: 'approve' | 'refuse', argsHash: string) => {
    setBusy(id);
    try {
      await api(`/admin/approvals/${id}/decide`, {
        method: 'POST',
        headers: { 'Idempotency-Key': `react-${id}-${Date.now()}` },
        body: JSON.stringify({ decision, args_hash: argsHash, comment: note || null }),
      });
      reload();
    } catch (e: any) {
      alert(e.message);
    } finally {
      setBusy(null);
    }
  };

  const approvals = data?.approvals || [];
  const pending = approvals.filter((a: any) => a.status === 'pending');

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <CheckSquare size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Approval Center</h1>
        </div>
        <button onClick={reload} className="flex items-center gap-1 text-sm text-slate-400 hover:text-white">
          <RefreshCw size={14} /> Refresh
        </button>
      </div>
      <p className="text-sm text-slate-400">
        Signed in as {user?.email} ({user?.role}). Approvals are decided by the Approver role.
      </p>
      {loading && <div className="text-slate-400">Loading...</div>}
      {error && <div className="text-red-400">{error}</div>}
      {pending.length === 0 && !loading && (
        <div className="rounded-md border border-dashed border-slate-700 p-6 text-center text-xs text-slate-500">
          No pending approvals
        </div>
      )}
      <div className="space-y-3">
        {pending.map((a: any) => (
          <div key={a.id} className="rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs text-cyan-400">{a.id}</span>
              <span className="text-xs text-slate-500">{a.tool_name}</span>
            </div>
            <pre className="text-xs text-slate-300 bg-slate-950 p-2 rounded overflow-auto max-h-40">
              {JSON.stringify(a.arguments, null, 2)}
            </pre>
            <div className="text-xs text-slate-500">
              expires {new Date(a.expires_at).toLocaleString()}
            </div>
            <input
              className="w-full p-2 rounded bg-slate-800 text-sm"
              placeholder="decision note (optional)"
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
            <div className="flex gap-2">
              <button
                disabled={busy === a.id}
                onClick={() => decide(a.id, 'approve', a.args_hash)}
                className="px-3 py-1.5 rounded bg-emerald-600 text-sm disabled:opacity-50"
              >
                Approve
              </button>
              <button
                disabled={busy === a.id}
                onClick={() => decide(a.id, 'refuse', a.args_hash)}
                className="px-3 py-1.5 rounded bg-red-600 text-sm disabled:opacity-50"
              >
                Refuse
              </button>
            </div>
          </div>
        ))}
      </div>
      <h2 className="text-lg font-semibold mt-6">All approvals</h2>
      <div className="space-y-2">
        {approvals.map((a: any) => (
          <div key={a.id} className="rounded border border-slate-800 p-3 text-xs flex justify-between">
            <span className="font-mono text-cyan-400">{a.id.slice(0, 8)}</span>
            <span>{a.tool_name}</span>
            <span className={a.status === 'approved' ? 'text-emerald-400' : a.status === 'refused' ? 'text-red-400' : 'text-yellow-400'}>
              {a.status}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}