import { ShieldCheck, CheckCircle2 } from 'lucide-react';
import Card from '@/components/ui/Card';
import type { SecurityProfile } from '@/types/applications';
import { riskTierTheme } from '../lib/theme';

export default function SecurityProfilePanel({ profile }: { profile: SecurityProfile }) {
  return (
    <Card
      title="Security Profile"
      subtitle={profile.name}
      action={
        <span className={`rounded border px-2 py-0.5 text-[10px] uppercase ${riskTierTheme[profile.riskTier]}`}>
          {profile.riskTier}
        </span>
      }
    >
      <p className="mb-3 text-xs text-slate-400">{profile.description}</p>
      <p className="mb-1.5 flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-slate-500">
        <ShieldCheck size={11} /> Active controls
      </p>
      <ul className="space-y-1">
        {profile.controls.map((c) => (
          <li key={c} className="flex items-center gap-1.5 text-[11px] text-slate-300">
            <CheckCircle2 size={11} className="text-emerald-400" />
            <span className="font-mono">{c}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}
