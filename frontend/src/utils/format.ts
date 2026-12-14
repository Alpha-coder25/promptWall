export function formatCompact(value: number): string {
  return new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 }).format(value);
}
export function formatNumber(value: number): string {
  return new Intl.NumberFormat('en').format(value);
}
export function formatPct(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}
