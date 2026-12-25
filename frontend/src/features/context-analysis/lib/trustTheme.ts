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
  standard: {
    label: 'Standard',
    text: 'text-yellow-300',
    border: 'border-yellow-500/40',
    bg: 'bg-yellow-500/10',
    dot: 'bg-yellow-400',
  },
  untrusted: {
    label: 'Untrusted external',
    text: 'text-red-300',
    border: 'border-red-500/40',
    bg: 'bg-red-500/10',
    dot: 'bg-red-400',
  },
};

export const roleAccent: Record<string, string> = {
  system: 'text-cyan-300',
  user: 'text-yellow-300',
  assistant: 'text-slate-300',
  tool_output: 'text-sky-300',
  retrieved_document: 'text-purple-300',
};
