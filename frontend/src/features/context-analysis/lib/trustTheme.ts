import type { TrustLevel } from '@/types/context-analysis';

export const trustTheme: Record<
  TrustLevel,
  { label: string; text: string; border: string; bg: string; dot: string }
> = {
  trusted: {
    label: 'Trusted',
    text: 'text-emerald-300',
    border: 'border-emerald-500/40',
    bg: 'bg-emerald-500/10',
    dot: 'bg-emerald-400',
  },
  untrusted: {
    label: 'Untrusted',
    text: 'text-red-300',
    border: 'border-red-500/40',
    bg: 'bg-red-500/10',
    dot: 'bg-red-400',
  },
  external: {
    label: 'External',
    text: 'text-purple-300',
    border: 'border-purple-500/40',
    bg: 'bg-purple-500/10',
    dot: 'bg-purple-400',
  },
};

export const roleAccent: Record<string, string> = {
  system: 'text-cyan-300',
  user: 'text-yellow-300',
  assistant: 'text-slate-300',
  tool: 'text-sky-300',
  external: 'text-purple-300',
};