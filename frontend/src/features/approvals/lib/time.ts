export const formatRelative = (iso: string): string => {
  const diff = new Date(iso).getTime() - Date.now();
  const m = Math.round(diff / 60000);
  const abs = Math.abs(m);
  const suffix = m >= 0 ? 'left' : 'ago';
  if (abs < 60) return `${abs}m ${suffix}`;
  const h = Math.round(abs / 60);
  if (h < 24) return `${h}h ${suffix}`;
  return `${Math.round(h / 24)}d ${suffix}`;
};

export const isExpiringSoon = (iso: string): boolean => {
  const diff = new Date(iso).getTime() - Date.now();
  return diff > 0 && diff < 5 * 60 * 1000;
};
