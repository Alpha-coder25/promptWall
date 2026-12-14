import { ShieldAlert } from 'lucide-react';
import ThreatOverviewCards from './components/ThreatOverviewCards';
import CategoryBreakdown from './components/CategoryBreakdown';
import DetectionHistory from './components/DetectionHistory';
import DetectionSignalLibrary from './components/DetectionSignalLibrary';
import FalsePositiveReview from './components/FalsePositiveReview';
import NormalizationInspector from './components/NormalizationInspector';

export default function ThreatDetectionPage() {
  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center gap-2">
          <ShieldAlert size={18} className="text-cyan-400" />
          <h1 className="text-xl font-semibold">Threat Detection</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))]">
          Detection engine status, normalized signals, and false-positive review
        </p>
      </div>

      <ThreatOverviewCards />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <CategoryBreakdown />
        <DetectionHistory />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <DetectionSignalLibrary />
        <FalsePositiveReview />
      </div>

      <NormalizationInspector />
    </div>
  );
}
