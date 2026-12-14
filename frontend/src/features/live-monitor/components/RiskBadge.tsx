export default function RiskBadge({ score }: { score: number }) {
  const tone =
    score >= 80 ? 'bg-red-500/15 text-red-400 border-red-500/30'
    : score >= 60 ? 'bg-orange-500/15 text-orange-400 border-orange-500/30'
    : score >= 40 ? 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30'
    : 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30';
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-semibold tabular-nums ${tone}`}>
      {score}
    </span>
  );
}