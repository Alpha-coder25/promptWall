export default function Topbar() {
  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-[hsl(var(--border))] px-6">
      <div>
        <p className="text-sm font-medium text-[hsl(var(--text))]">Security Operations</p>
        <p className="text-xs text-[hsl(var(--muted))]">Workspace overview</p>
      </div>
      <div className="flex items-center gap-2 text-xs text-emerald-300" title="All page data comes from the live Custos API.">
        <span aria-hidden="true" className="size-2 rounded-full bg-emerald-400" />
        Console: live API data
      </div>
    </header>
  );
}