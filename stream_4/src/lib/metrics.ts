import { formatMonth } from './format';

type Kind = 'pct' | 'points' | 'number' | 'count';

/** Plain-language names for the metrics in contracts/03_model_interface.md. */
export const METRICS: Record<string, { label: string; help: string; kind: Kind }> = {
  precision_at_k: { label: 'Alerts that spiked', help: 'Of the judged alerts, the share where the price did rise 15% or more.', kind: 'pct' },
  base_rate: { label: 'How often spikes happen', help: 'Share of all market-months that spiked. Picking markets at random would hit this often.', kind: 'pct' },
  lift_over_rule: { label: 'Better than the 3-month rule by', help: '"Alerts that spiked" for the model minus the same for the rule. Above 0 means the model did better.', kind: 'points' },
  recall_at_k: { label: 'Spikes caught', help: 'Of all spikes in reporting markets (scored or not), the share that were on the alert list.', kind: 'pct' },
  pr_auc: { label: 'Ranking quality (PR-AUC)', help: 'How well the scores put spiking markets first. Compare it with how often spikes happen: higher is better.', kind: 'number' },
  brier: { label: 'Score error (Brier)', help: 'Lower is better. Blank for the rule, whose score is not a probability.', kind: 'number' },
  n_alerts: { label: 'Alerts judged', help: 'Alerts whose 3 months have passed and that had a price to judge them by.', kind: 'count' },
  n_positive: { label: 'Spikes in the period', help: 'Market-months that spiked, among all reporting markets.', kind: 'count' },
  n_months: { label: 'Months covered', help: '', kind: 'count' },
  n_months_cap_binds: { label: 'Months with more than 5 markets', help: 'Only in these months did the list have to leave markets out.', kind: 'count' },
};

/** Headline metrics first, then the rest in contract order, then anything unknown. */
export const metricOrder = (names: string[]) => {
  const known = Object.keys(METRICS);
  return [...names].sort((a, b) => (known.indexOf(a) + 1 || 999) - (known.indexOf(b) + 1 || 999));
};

export function formatMetric(name: string, v: number | null): string {
  if (v === null) return '–';
  switch (METRICS[name]?.kind) {
    case 'pct':
      return `${(v * 100).toFixed(0)}%`;
    case 'points': {
      const p = v * 100;
      return `${p > 0 ? '+' : ''}${p.toFixed(1)} pts`;
    }
    case 'count':
      return String(Math.round(v));
    default:
      return Number.isInteger(v) ? String(v) : v.toFixed(3);
  }
}

/** "matured_12m_to_2026-06" -> "12 months to Jun 2026"; "wf_2024-07_2024-12_febmar" -> "Test Jul 2024 – Dec 2024 (Feb–Mar)". */
export function windowLabel(w: string): string {
  let rest = w;
  let season = '';
  if (rest.endsWith('_febmar')) [rest, season] = [rest.slice(0, -7), ' (Feb–Mar only)'];
  else if (rest.endsWith('_rest')) [rest, season] = [rest.slice(0, -5), ' (other months)'];
  let m = /^matured_(\d+)m_to_(\d{4}-\d{2})$/.exec(rest);
  if (m) return `${m[1]} months to ${formatMonth(m[2])}${season}`;
  m = /^wf_(\d{4}-\d{2})_(\d{4}-\d{2})$/.exec(rest);
  if (m) return `Test ${formatMonth(m[1])} – ${formatMonth(m[2])}${season}`;
  return w;
}
