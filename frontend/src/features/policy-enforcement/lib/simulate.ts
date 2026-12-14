import type { Condition, Policy, SimulationSample, SimulationResult } from '@/types/policy-enforcement';

const evalCondition = (c: Condition, s: SimulationSample): boolean => {
  const v = (s as any)[c.field];
  if (v === undefined) return false;
  switch (c.operator) {
    case 'equals': return v === c.value;
    case 'not_equals': return v !== c.value;
    case 'gt': return Number(v) > Number(c.value);
    case 'lt': return Number(v) < Number(c.value);
    case 'gte': return Number(v) >= Number(c.value);
    case 'lte': return Number(v) <= Number(c.value);
    case 'contains': return String(v).includes(String(c.value));
    case 'in': return Array.isArray(c.value) && c.value.includes(v);
    default: return false;
  }
};

export const simulate = (policies: Policy[], sample: SimulationSample): SimulationResult => {
  const ordered = [...policies].filter((p) => p.enabled).sort((a, b) => a.priority - b.priority);
  for (const p of ordered) {
    const matches = p.logic === 'AND'
      ? p.conditions.every((c) => evalCondition(c, sample))
      : p.conditions.some((c) => evalCondition(c, sample));
    if (matches) {
      return {
        sampleId: sample.id,
        requestId: sample.requestId,
        matched: true,
        matchedPolicyId: p.id,
        decision: p.action.type,
        reason: `Matched "${p.name}" (priority ${p.priority})`,
      };
    }
  }
  return {
    sampleId: sample.id,
    requestId: sample.requestId,
    matched: false,
    decision: 'Allow',
    reason: 'No policy matched — default allow',
  };
};