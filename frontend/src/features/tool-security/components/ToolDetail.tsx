import { ShieldAlert, ShieldCheck, Ban, Lock, Wrench } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { Tool } from '@/types/tool-security';
import { riskTheme, authTheme } from '../lib/riskTheme';

export default function ToolDetail({ tool }: { tool: Tool }) {
  const r = riskTheme[tool.riskLevel];
  const a = authTheme[tool.authorization];

  return (
    <Card
      title="Tool Identification"
      subtitle={tool.description}
      action={
        <div className="flex items-center gap-2">
          <span className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[10px] uppercase ${r.bg} ${r.text} ${r.border}`}>
            <ShieldAlert size={11} /> {tool.riskLevel}
          </span>
          <span className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] uppercase ${a.bg} ${a.text}`}>
            {tool.authorization === 'authorized' ? <ShieldCheck size={11} /> : <Lock size={11} />}
            {tool.authorization}
          </span>
        </div>
      }
    >
      <div className="mb-3 grid grid-cols-2 gap-2 text-xs">
        <div><p className="text-slate-500">Tool ID</p><p className="font-mono text-cyan-400">{tool.id}</p></div>
        <div><p className="text-slate-500">Category</p><p>{tool.category}</p></div>
        <div><p className="text-slate-500">Owner</p><p>{tool.owner}</p></div>
        <div><p className="text-slate-500">Last updated</p><p>{new Date(tool.lastUpdated).toLocaleDateString()}</p></div>
      </div>

      {/* Allowed operations */}
      <div className="mb-3">
        <p className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))]">
          <Wrench size={12} /> Allowed Operations
        </p>
        <div className="flex flex-wrap gap-1.5">
          {tool.allowedOperations.map((op) => (
            <span key={op} className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-mono text-emerald-400">
              {op}
            </span>
          ))}
        </div>
      </div>

      {/* Restricted arguments */}
      <div className="mb-3">
        <p className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))]">
          <Ban size={12} /> Restricted Arguments
        </p>
        <div className="flex flex-wrap gap-1.5">
          {tool.restrictedArgs.length === 0 && <span className="text-[11px] text-slate-500">None</span>}
          {tool.restrictedArgs.map((arg) => (
            <span key={arg} className="rounded border border-red-500/30 bg-red-500/10 px-2 py-0.5 text-[11px] font-mono text-red-400">
              {arg}
            </span>
          ))}
        </div>
      </div>

      {/* Argument constraints */}
      <div>
        <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))]">
          Argument Constraints
        </p>
        <ul className="space-y-1.5">
          {tool.constraints.map((c) => (
            <li key={c.arg} className="rounded-md border border-[hsl(var(--border))] p-2 text-[11px]">
              <div className="flex items-center justify-between">
                <span className="font-mono text-slate-200">{c.arg}</span>
                <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">{c.type}</span>
              </div>
              <div className="mt-1 flex flex-wrap gap-1.5 text-[11px] text-slate-400">
                {c.required && <span className="rounded bg-yellow-500/10 px-1.5 text-yellow-400">required</span>}
                {c.pattern && <code className="rounded bg-black/40 px-1.5 font-mono text-cyan-300">{c.pattern}</code>}
                {c.allowed && <span>∈ [{c.allowed.join(', ')}]</span>}
                {c.min !== undefined && c.max !== undefined && <span>range [{c.min}, {c.max}]</span>}
              </div>
              {c.note && <p className="mt-0.5 text-[10px] text-slate-500">{c.note}</p>}
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}
