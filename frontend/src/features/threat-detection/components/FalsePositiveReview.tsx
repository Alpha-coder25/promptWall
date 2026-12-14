import { useState } from 'react';
import { Check, X } from 'lucide-react';
import Card from '@/components/ui/Card';
import { falsePositives as seed } from '@/services/mock/threat-detection';
import type { FalsePositiveReview as FPR } from '@/types/threat-detection';

export default function FalsePositiveReview() {
  const [items, setItems] = useState<FPR[]>(seed);

  const update = (id: string, status: FPR['status']) =>
    setItems((prev) => prev.map((f) => (f.id === id ? { ...f, status } : f)));

  const pending = items.filter((i) => i.status === 'pending').length;

  return (
    <Card title="False-Positive Review" subtitle={`${pending} pending review`}>
      <ul className="space-y-2">
        {items.map((f) => (
          <li key={f.id} className="rounded-lg border border-[hsl(var(--border))] p-3">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="text-sm font-medium">{f.signalName}</p>
                <p className="text-[11px] text-slate-500">
                  {f.application} · {f.detectionId} · reported by {f.reportedBy} · {f.reportedAt}
                </p>
                <p className="mt-1 text-xs text-slate-400">“{f.reason}”</p>
              </div>
              <span className={`shrink-0 rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${
                f.status === 'accepted' ? 'border-emerald-500/30 text-emerald-400'
                : f.status === 'rejected' ? 'border-red-500/30 text-red-400'
                : 'border-yellow-500/30 text-yellow-400'
              }`}>{f.status}</span>
            </div>
            {f.status === 'pending' && (
              <div className="mt-2 flex gap-2">
                <button
                  onClick={() => update(f.id, 'accepted')}
                  className="inline-flex items-center gap-1 rounded-md bg-emerald-500/15 px-2 py-1 text-[11px] text-emerald-400 hover:bg-emerald-500/25"
                >
                  <Check size={12} /> Accept FP
                </button>
                <button
                  onClick={() => update(f.id, 'rejected')}
                  className="inline-flex items-center gap-1 rounded-md bg-red-500/15 px-2 py-1 text-[11px] text-red-400 hover:bg-red-500/25"
                >
                  <X size={12} /> Reject
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </Card>
  );
}