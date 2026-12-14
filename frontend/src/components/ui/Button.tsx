import type { ButtonHTMLAttributes, ReactNode } from 'react';

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'ghost' | 'outline';
  size?: 'sm' | 'md';
  icon?: ReactNode;
}

export default function Button({ variant = 'primary', size = 'md', icon, children, className = '', ...rest }: Props) {
  const base = 'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors';
  const sizes = { sm: 'px-3 py-1.5 text-xs', md: 'px-4 py-2 text-sm' };
  const variants = {
    primary: 'bg-cyan-500 text-slate-950 hover:bg-cyan-400',
    ghost: 'hover:bg-white/5 text-slate-300',
    outline: 'border border-[hsl(var(--border))] hover:bg-white/5 text-slate-300',
  };
  return (
    <button className={`${base} ${sizes[size]} ${variants[variant]} ${className}`} {...rest}>
      {icon}{children}
    </button>
  );
}