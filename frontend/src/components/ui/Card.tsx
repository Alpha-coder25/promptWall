import type { ReactNode } from 'react';

interface CardProps {
  title?: ReactNode;
  subtitle?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}

export default function Card({ title, subtitle, action, children, className = '' }: CardProps) {
  return (
    <section className={`rounded-xl border border-[hsl(var(--border))] bg-[hsl(var(--surface))] ${className}`}>
      {(title || subtitle || action) && (
        <header className="flex items-start justify-between gap-3 border-b border-[hsl(var(--border))] px-4 py-3">
          <div>
            {title && <h2 className="text-sm font-semibold text-[hsl(var(--text))]">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-[hsl(var(--muted))]">{subtitle}</p>}
          </div>
          {action}
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}
