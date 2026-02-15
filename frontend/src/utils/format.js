export function formatScore(score) {
  if (score == null) return '—';
  return Number(score).toFixed(1);
}

export function formatChange(change) {
  if (change == null || change === 0) return '—';
  const prefix = change > 0 ? '+' : '';
  return `${prefix}${Number(change).toFixed(1)}`;
}

export function formatRankChange(change) {
  if (change == null || change === 0) return null;
  if (change > 0) return { text: `+${change}`, class: 'text-emerald-400', arrow: '▲' };
  return { text: `${change}`, class: 'text-red-400', arrow: '▼' };
}

export function sentimentLabel(score) {
  if (score >= 65) return { text: 'Positive', class: 'text-emerald-400' };
  if (score <= 35) return { text: 'Negative', class: 'text-red-400' };
  return { text: 'Neutral', class: 'text-yellow-400' };
}
