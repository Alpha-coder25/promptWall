import { RefreshCw, ShieldAlert } from 'lucide-react';
import Card from '@/components/ui/Card';
import { useFetch } from '@/lib/useFetch';
import ThreatOverviewCards from './components/ThreatOverviewCards';
import CategoryBreakdown from './components/CategoryBreakdown';
import DetectionHistory from './components/DetectionHistory';
import DetectionSignalLibrary from './components/DetectionSignalLibrary';
import DetectionLayers from './components/DetectionLayers';
import NormalizationInspector from './components/NormalizationInspector';
import type { DetectionData } from '@/types/threat-detection';

export default function ThreatDetectionPage() {
  const { data, error, loading, reload } = useFetch<DetectionData>('/admin/detections');

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <ShieldAlert size={18} className="text-cyan-400" />
            <h1 className="text-xl font-semibold">Threat Detection</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))]">
            Real detections from requests in this project
          </p>
        </div>
        <button
          onClick={reload}
          className="flex items-center gap-1 text-sm text-slate-400 hover:text-white"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {loading && <div className="text-sm text-slate-400">Loading detections...</div>}
      {error && <div className="text-sm text-red-400">{error}</div>}

      {!loading && !error && data && !data.has_activity && (
        <Card title="No detections yet" subtitle="Nothing has been inspected for this project">
          <p className="text-sm text-[hsl(var(--muted))]">
            Run an agent demo, for example
            <code className="mx-1 rounded bg-black/30 px-1.5 py-0.5 text-xs">python demo/llm_agents.py</code>,
            then press Refresh. Real detections and signals appear here.
          </p>
        </Card>
      )}

      {!loading && !error && data && data.has_activity && (
        <>
          <ThreatOverviewCards overview={data.overview} />

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <CategoryBreakdown data={data.categories} />
            <DetectionHistory records={data.history} />
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <DetectionSignalLibrary signals={data.signals} />
            <DetectionLayers layers={data.layers} />
          </div>

          <NormalizationInspector
            requestId={data.normalization.request_id}
            stages={data.normalization.stages}
          />
        </>
      )}
    </div>
  );
}
