import type { StageKind, TimelineEvent } from '@/types/investigations';
import { stageIcon, stageLabel } from '../lib/icons';
import { stageIconColor } from '../lib/theme';

const stageOrder: StageKind[] = [
  'initial-request', 'normalization', 'threat-detection', 'context-evaluation',
  'policy-decision', 'authorization', 'execution', 'evidence',
];

interface Props {
  events: TimelineEvent[];
  onJump: (id: string) => void;
}

export default function StageNav({ events, onJump }: Props) {
  return (
    <div className="rounded-xl border border-[hsl(var(--border))] bg-[hsl(var(--surface))] p-3">
      <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">Investigation chain</p>
      <ol className="flex flex-wrap items-center gap-1.5 text-[11px]">
        {stageOrder.map((s, i) => {
          const ev = events.find((e) => e.stage === s);
          const Icon = stageIcon(s);
          const color = stageIconColor[s];
          const done = !!ev;
          return (
            <li key={s} className="flex items-center gap-1.5">
              <button
                onClick={() => ev && onJump(ev.id)}
                className={`flex items-center gap-1.5 rounded-md border px-2 py-1 transition-colors ${
                  done ? 'border-[hsl(var(--border))] hover:bg-white/5' : 'border-dashed border-slate-700 text-slate-600'
                }`}
              >
                <Icon size={12} className={done ? color : 'text-slate-600'} />
                <span className={done ? 'text-slate-300' : 'text-slate-600'}>{stageLabel(s)}</span>
              </button>
              {i < stageOrder.length - 1 && <span className="text-slate-700">›</span>}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
