import { describe, expect, it } from 'vitest';
import { checkAlerts, expectedK } from './checks';
import { alertsExample } from '../test/contract';

describe('K = min(5, markets reporting)', () => {
  it.each([
    [0, 0],
    [1, 1],
    [4, 4],
    [5, 5],
    [16, 5],
  ])('%i reporting -> K = %i', (n, k) => expect(expectedK(n)).toBe(k));
});

describe('checkAlerts', () => {
  it('accepts the contract example', () => {
    expect(checkAlerts(alertsExample())).toEqual([]);
  });

  it('flags a wrong K', () => {
    expect(checkAlerts({ ...alertsExample(), k: 5 }).join(' ')).toMatch(/min\(5, 4 markets reporting\) = 4/);
  });

  it('flags counts that do not match the lists', () => {
    const r = alertsExample();
    expect(checkAlerts({ ...r, alerts_shown: 2 }).join(' ')).toMatch(/alerts_shown is 2/);
    expect(checkAlerts({ ...r, not_scored_count: 0 }).join(' ')).toMatch(/not_scored_count is 0/);
  });

  it('flags a score that rises down the list', () => {
    const r = alertsExample();
    r.alerts[1].score = 0.9;
    expect(checkAlerts(r).join(' ')).toMatch(/ranked below/);
  });

  it('flags a tie inside 0..1 that is not in market_id order', () => {
    const r = alertsExample();
    r.alerts[0] = { ...r.alerts[0], score: 0.5, market_id: 9000 };
    r.alerts[1] = { ...r.alerts[1], score: 0.5, market_id: 10 };
    expect(checkAlerts(r).join(' ')).toMatch(/tie at score 0.5/);
  });

  it('allows any order for ties at 0, because clipping hides the true order', () => {
    const r = alertsExample();
    r.alerts[1] = { ...r.alerts[1], score: 0, market_id: 9000 };
    r.alerts[2] = { ...r.alerts[2], score: 0, market_id: 10 };
    expect(checkAlerts(r)).toEqual([]);
  });

  it('flags more alerts than K', () => {
    const r = alertsExample();
    r.alerts.push({ ...r.alerts[2], rank: 4, market_id: 1, score: 0.1 });
    r.alerts.push({ ...r.alerts[2], rank: 5, market_id: 2, score: 0.05 });
    r.alerts_shown = 5;
    expect(checkAlerts(r).join(' ')).toMatch(/more than k = 4/);
  });
});
