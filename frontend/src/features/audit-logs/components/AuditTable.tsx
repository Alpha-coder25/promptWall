import { Fragment } from 'react';
import { useState } from 'react';
import { ShieldCheck, ShieldAlert, ShieldX, ChevronDown, ChevronRight } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { AuditLog } from '@/types/audit-logs';
import { actionTone, actorTone, decisionTone, integrityTone } from '../lib/theme';

const IntegrityIcon = ({ status }: { status: AuditLog['integrity'] }) => {
  if (status === 'verified') return <ShieldCheck size={12} />;
  if (status === 'unverified') return <ShieldAlert size={12} />;
  return <ShieldX size={12} />;
};

export default function AuditTable({ logs }: { logs: AuditLog[] }) {
  const [open, setOpen] = useState<Set<string>>(new Set());
  const toggle = (id: string) =>
    setOpen((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });

  return (
    <Card title="Audit Records" subtitle={`${logs.length} records · newest first`}>
      <div className="max-h-[calc(100vh-360px)] overflow-y-auto rounded-md border border-[hsl(var(--border))]">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 z-10 bg-[hsl(var(--surface-2))] text-[10px] uppercase tracking-wider text-[hsl(var(--muted))]">
            <tr>
              <th className="w-6 py-2" />
              <th className="py-2">Event ID</th>
              <th className="py-2">Timestamp</th>
              <th className="py-2">Actor</th>
              <th className="py-2">Application</th>
              <th className="py-2">Action</th>
              <th className="py-2">Decision</th>
              <th className="py-2">Policy</th>
              <th className="py-2">Integrity</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((l) => {
              const isOpen = open.has(l.id);
              return (
                <Fragment key={l.id}>
                  <tr
                    onClick={() => toggle(l.id)}
                    className="cursor-pointer border-b border-[hsl(var(--border))]/60 hover:bg-white/5"
                  >
                    <td className="py-2 pl-2 text-slate-500">{isOpen ? <ChevronDown size={12} /> : <ChevronRight size={12} />}</td>
                    <td className="py-2 font-mono text-[11px] text-cyan-400">{l.id}</td>
                    <td className="py-2 text-slate-400">{new Date(l.timestamp).toLocaleString()}</td>
                    <td className="py-2"><span className={actorTone[l.actorType]}>{l.actor}</span></td>
                    <td className="py-2 text-slate-300">{l.application}</td>
                    <td className={`py-2 font-mono text-[11px] ${actionTone[l.action]}`}>{l.action}</td>
                    <td className="py-2">
                      <span className={`rounded-md border px-1.5 py-0.5 text-[10px] uppercase ${decisionTone[l.decision]}`}>{l.decision}</span>
                    </td>
                    <td className="py-2 font-mono text-[11px] text-slate-300">{l.policyVersion}</td>
                    <td className="py-2">
                      <span className={`inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[10px] uppercase ${integrityTone[l.integrity]}`}>
                        <IntegrityIcon status={l.integrity} /> {l.integrity}
                      </span>
                    </td>
                  </tr>
                  {isOpen && (
                    <tr key={`${l.id}-detail`} className="border-b border-[hsl(var(--border))]/60 bg-black/30">
                      <td colSpan={9} className="px-3 py-3">
                        <div className="grid grid-cols-1 gap-3 text-[11px] sm:grid-cols-2">
                          <div>
                            <p className="mb-1 text-slate-500">prevHash</p>
                            <code className="block truncate font-mono text-[10px] text-slate-400">{l.prevHash}</code>
                            <p className="mt-1.5 mb-1 text-slate-500">currentHash</p>
                            <code className="block truncate font-mono text-[10px] text-slate-400">{l.currentHash}</code>
                          </div>
                          <div>
                            <p className="mb-1 text-slate-500">metadata</p>
                            <pre className="overflow-x-auto rounded bg-black/40 p-2 font-mono text-[10px] text-slate-300">{JSON.stringify(l.metadata, null, 2)}</pre>
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
