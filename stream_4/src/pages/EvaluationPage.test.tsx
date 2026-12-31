import { describe, expect, it } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithQuery } from '../test/render';
import { EvaluationPage, pivot } from './EvaluationPage';

describe('pivot', () => {
  it('makes one row per metric and one column per window', () => {
    const p = pivot([
      { window_label: 'matured_12m', metric: 'precision_at_k', value: 0.4 },
      { window_label: 'all', metric: 'precision_at_k', value: 0.3 },
      { window_label: 'matured_12m', metric: 'recall_at_k', value: null },
    ]);
    expect(p.windows).toEqual(['matured_12m', 'all']);
    expect(p.metrics).toEqual(['precision_at_k', 'recall_at_k']);
    expect(p.value('precision_at_k', 'all')).toBe(0.3);
    expect(p.value('recall_at_k', 'all')).toBeNull();
  });
});

describe('EvaluationPage', () => {
  it('labels the model as under evaluation and lists model versions', async () => {
    renderWithQuery(<EvaluationPage />);
    expect(screen.getByText('Under evaluation')).toBeInTheDocument();
    expect(await screen.findByRole('table', { name: 'Newest first' })).toBeInTheDocument();
  });

  it('explains the metrics in plain words, with a one-line summary', async () => {
    renderWithQuery(<EvaluationPage />);
    expect(await screen.findByText('Alerts that spiked')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: '12 months to Jun 2026' })).toBeInTheDocument();
    expect(screen.getByText(/of the judged alerts\s+spiked/)).toHaveTextContent(
      'Over the 12 months to Jun 2026, 31% of the judged alerts spiked, against 28% for a market picked at random. The model beat the 3-month rule by 4.2 pts.',
    );
  });
});
