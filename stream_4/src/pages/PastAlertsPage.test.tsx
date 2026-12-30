import { describe, expect, it, vi } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithQuery } from '../test/render';
import { accuracyExample } from '../test/contract';
import { PastAlertsPage } from './PastAlertsPage';

describe('PastAlertsPage on the contract example', () => {
  it('shows the outcome counts and labels every status in plain words', async () => {
    const ex = accuracyExample();
    renderWithQuery(<PastAlertsPage onOpenMarket={vi.fn()} />);
    expect(await screen.findByText('How past alerts turned out')).toBeInTheDocument();
    expect(screen.getAllByText(String(ex.counts.alerts)).length).toBeGreaterThan(0);
    const labels = { spike: 'Spike', no_spike: 'No spike', pending: 'Pending', no_data: 'No data to judge' } as const;
    for (const row of ex.rows) expect(screen.getAllByText(labels[row.status]).length).toBeGreaterThan(0);
  });
});
