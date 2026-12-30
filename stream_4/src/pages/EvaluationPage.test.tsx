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
});
