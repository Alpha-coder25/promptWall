import Card from '@/components/ui/Card';
import type { LayerCount } from '@/types/threat-detection';

export default function DetectionLayers({ layers }: { layers: LayerCount[] }) {
  const total = layers.reduce((sum, item) => sum + item.count, 0);
  return (
    <Card title="Detection Layers" subtitle="Real detection count by engine layer">
      {layers.length === 0 ? (
        <p className="py-6 text-center text-xs text-[hsl(var(--muted))]">No detections recorded.</p>
      ) : (
        <ul className="space-y-2">
          {layers.map((item) => (
            <li key={item.layer} className="rounded-lg border border-[hsl(var(--border))] p-3">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium capitalize text-slate-200">{item.layer}</span>
                <span className="tabular-nums text-slate-300">{item.count}</span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded bg-white/5">
                <div
                  className="bg-cyan-500"
                  style={{ width: `${total > 0 ? (item.count / total) * 100 : 0}%`, height: '100%' }}
                />
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
