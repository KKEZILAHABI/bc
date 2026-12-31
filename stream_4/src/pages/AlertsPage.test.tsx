import { describe, expect, it, vi } from 'vitest';
import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { server } from '../test/setup';
import { renderWithQuery } from '../test/render';
import { alertsExample, apiError } from '../test/contract';
import { AlertsPage } from './AlertsPage';

describe('AlertsPage on the contract example', () => {
  it('lists the alerts in rank order with source badges', async () => {
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    const list = await screen.findByRole('list', { name: /^Alerts,/ });
    const cards = within(list).getAllByRole('listitem');
    expect(cards.map((c) => within(c).getByLabelText(/^Rank/).textContent)).toEqual(['1', '2', '3']);
    expect(cards[0]).toHaveTextContent('Kibuye (Kisumu)');
    expect(within(list).getByText('Rule')).toBeInTheDocument();
  });

  it('puts the alerts on the map, numbered by rank, and opens a market when clicked', async () => {
    const open = vi.fn();
    renderWithQuery(<AlertsPage onOpenMarket={open} />);
    const map = await screen.findByRole('group', { name: /Map of Kenya/ });
    await userEvent.click(within(map).getByRole('button', { name: 'Alert 1: Kibuye (Kisumu)' }));
    expect(open).toHaveBeenCalledWith(5671);
  });

  it('explains why fewer alerts than K are shown', async () => {
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    expect(await screen.findByText(/K = min\(5, 4\) = 4\. 1 slot stayed empty/)).toBeInTheDocument();
  });

  it('lists not-scored markets with their reason, never as "no spike"', async () => {
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    const box = await screen.findByRole('region', { name: 'Markets not scored' });
    expect(box).toHaveTextContent('Wakulima (Nairobi)');
    expect(box).toHaveTextContent('No price 3 months ago');
    expect(box).toHaveTextContent(/does not mean "no spike"/);
  });

  it('marks a replayed list', async () => {
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    expect(await screen.findByText(/It was not a live warning/)).toBeInTheDocument();
  });

  it('warns loudly about stub output', async () => {
    server.use(http.get('/api/v1/alerts', () => HttpResponse.json({ ...alertsExample(), is_stub: true })));
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    expect(await screen.findByText(/Stream 3 stand-in/)).toBeInTheDocument();
  });

  it('shows a contract banner when the API breaks the rules', async () => {
    server.use(http.get('/api/v1/alerts', () => HttpResponse.json({ ...alertsExample(), k: 5 })));
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    expect(await screen.findByText(/breaks the contract/)).toBeInTheDocument();
  });

  it('says so when a month has prices but was not scored (404 month_not_scored)', async () => {
    server.use(http.get('/api/v1/alerts', () => apiError(404, 'month_not_scored')));
    renderWithQuery(<AlertsPage month="2021-02" onOpenMarket={vi.fn()} />);
    expect(await screen.findByText(/Feb 2021 has prices but has not been scored/)).toBeInTheDocument();
  });

  it('shows the API error code for other failures', async () => {
    server.use(http.get('/api/v1/alerts', () => apiError(503, 'database_unavailable', 'Database is down')));
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    // the page retries once before showing the error
    expect(await screen.findByRole('alert', {}, { timeout: 4000 })).toHaveTextContent('Database is down (database_unavailable)');
  });

  it('asks for the rule-v1 list for the same month when comparing', async () => {
    const seen: (string | null)[] = [];
    server.use(
      http.get('/api/v1/alerts', ({ request }) => {
        seen.push(new URL(request.url).searchParams.get('model_version_id'));
        return HttpResponse.json(alertsExample());
      }),
    );
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    await userEvent.click(await screen.findByLabelText(/Compare with the 3-month rule/));
    expect(await screen.findByRole('list', { name: '3-month rule, same month' })).toBeInTheDocument();
    expect(seen).toContain('rule-v1');
  });

  it('says when the rule alone ranks the markets, and explains a 0.00 rule score', async () => {
    const r = alertsExample();
    const rule = {
      ...r,
      model: 'rule_3m' as const,
      model_version_id: 'rule-v1',
      alerts: [{ ...r.alerts[2], rank: 1, score: 0 }],
      alerts_shown: 1,
    };
    server.use(http.get('/api/v1/alerts', () => HttpResponse.json(rule)));
    renderWithQuery(<AlertsPage onOpenMarket={vi.fn()} />);
    expect(await screen.findByText(/No trained model is active/)).toBeInTheDocument();
    expect(screen.getByText(/A rule score of 0.00 means the price did not rise/)).toBeInTheDocument();
    expect(screen.queryByLabelText(/Compare with the 3-month rule/)).not.toBeInTheDocument();
  });
});
