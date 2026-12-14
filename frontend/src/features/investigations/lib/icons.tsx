import {
  Inbox, Wand2, ShieldAlert, ScanSearch, Scale, UserCheck, PlayCircle, FolderLock,
} from 'lucide-react';
import type { StageKind } from '@/types/investigations';

export const stageIcon = (kind: StageKind) => {
  const map = {
    'initial-request': Inbox,
    normalization: Wand2,
    'threat-detection': ShieldAlert,
    'context-evaluation': ScanSearch,
    'policy-decision': Scale,
    authorization: UserCheck,
    execution: PlayCircle,
    evidence: FolderLock,
  } as const;
  return map[kind];
};

export const stageLabel = (kind: StageKind): string => {
  const labels = {
    'initial-request': 'Initial Request',
    normalization: 'Normalization',
    'threat-detection': 'Threat Detection',
    'context-evaluation': 'Context Evaluation',
    'policy-decision': 'Policy Decision',
    authorization: 'Authorization',
    execution: 'Execution',
    evidence: 'Evidence',
  } as const;
  return labels[kind];
};
