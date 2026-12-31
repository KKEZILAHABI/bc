import { describe, expect, it } from 'vitest';
import { formatMetric, metricOrder, windowLabel } from './metrics';

describe('plain-language metrics', () => {
  it('names the windows in words', () => {
    expect(windowLabel('matured_12m_to_2026-06')).toBe('12 months to Jun 2026');
    expect(windowLabel('wf_2024-07_2024-12_febmar')).toBe('Test Jul 2024 – Dec 2024 (Feb–Mar only)');
    expect(windowLabel('something_else')).toBe('something_else');
  });

  it('formats shares as percentages and lift as points', () => {
    expect(formatMetric('precision_at_k', 0.3125)).toBe('31%');
    expect(formatMetric('lift_over_rule', 0.0417)).toBe('+4.2 pts');
    expect(formatMetric('n_alerts', 48)).toBe('48');
    expect(formatMetric('brier', null)).toBe('–');
  });

  it('puts the headline metrics first', () => {
    expect(metricOrder(['n_months', 'brier', 'precision_at_k', 'mystery'])).toEqual(['precision_at_k', 'brier', 'n_months', 'mystery']);
  });
});
