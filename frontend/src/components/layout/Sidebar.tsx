import { LayoutDashboard, Radio, ShieldAlert, ScanSearch, Scale, Wrench, CheckSquare, ChartNoAxesCombined, SearchCheck, ListChecks, AppWindow, Plug, ShieldCheck } from 'lucide-react';
import { NavLink } from 'react-router-dom';

const items = [
  ['dashboard', 'Overview', LayoutDashboard],
  ['live-monitor', 'Live Monitor', Radio],
  ['threat-detection', 'Threat Detection', ShieldAlert],
  ['context-analysis', 'Context Analysis', ScanSearch],
  ['policy-enforcement', 'Policy Enforcement', Scale],
  ['tool-security', 'Tool Security', Wrench],
  ['approvals', 'Approvals', CheckSquare],
  ['risk-analytics', 'Risk Analytics', ChartNoAxesCombined],
  ['investigations', 'Investigations', SearchCheck],
  ['audit-logs', 'Audit Logs', ListChecks],
  ['applications', 'Applications', AppWindow],
  ['integrations', 'Integrations', Plug],
] as const;

export default function Sidebar() {
  return (
    <aside className="hidden w-60 shrink-0 flex-col border-r border-[hsl(var(--border))] bg-[hsl(var(--surface))] px-3 py-5 md:flex">
      <div className="mb-6 flex items-center gap-3 px-2">
        <span className="flex size-9 items-center justify-center rounded-lg bg-cyan-400/10 text-cyan-300"><ShieldCheck size={19} /></span>
        <div><p className="text-sm font-semibold">Custos</p><p className="text-[10px] uppercase text-[hsl(var(--muted))]">AI security</p></div>
      </div>
      <nav aria-label="Primary navigation" className="space-y-0.5 overflow-y-auto">
        {items.map(([path, label, Icon]) => (
          <NavLink key={path} to={`/${path}`} className={({ isActive }) => `flex items-center gap-3 rounded-md px-3 py-2 text-sm ${isActive ? 'bg-cyan-400/10 text-cyan-300' : 'text-[hsl(var(--muted))] hover:bg-white/5 hover:text-[hsl(var(--text))]'}`}>
            <Icon size={16} /><span>{label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}