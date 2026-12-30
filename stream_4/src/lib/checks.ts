import type { AlertsResponse } from '../api/types';

export const expectedK = (marketsReporting: number) => Math.min(5, marketsReporting);

/**
 * Checks an /alerts response against contracts 1 and 5. Returns the problems
 * found (empty = OK). The page shows them in a red banner, so a contract break
 * is seen during integration instead of being shown to an officer as real data.
 *
 * Ranking (contract 1): rank on the UNCLIPPED score, highest first, then market_id
 * lowest first; the score is clipped to 0..1 afterwards. So stored scores never
 * increase down the list, and a tie strictly between 0 and 1 must be in
 * market_id order. Ties at exactly 0 or 1 may be in any order (clipping hides them).
 */
export function checkAlerts(r: AlertsResponse): string[] {
  const p: string[] = [];
  if (r.k !== expectedK(r.markets_reporting)) {
    p.push(`k is ${r.k}, but min(5, ${r.markets_reporting} markets reporting) = ${expectedK(r.markets_reporting)}`);
  }
  if (r.alerts_shown !== r.alerts.length) p.push(`alerts_shown is ${r.alerts_shown}, but ${r.alerts.length} alerts were sent`);
  if (r.not_scored_count !== r.not_scored.length) {
    p.push(`not_scored_count is ${r.not_scored_count}, but ${r.not_scored.length} not-scored markets were sent`);
  }
  if (r.alerts.length > r.k) p.push(`${r.alerts.length} alerts were sent, more than k = ${r.k}`);
  if (r.alerts.length + r.not_scored.length > r.markets_reporting) {
    p.push(`alerts plus not-scored markets (${r.alerts.length + r.not_scored.length}) exceed markets reporting (${r.markets_reporting})`);
  }
  r.alerts.forEach((a, i) => {
    if (a.rank !== i + 1) p.push(`${a.market_name} has rank ${a.rank}, expected ${i + 1}`);
    if (a.score < 0 || a.score > 1) p.push(`${a.market_name} has score ${a.score}, outside 0 to 1`);
  });
  for (let i = 1; i < r.alerts.length; i++) {
    const a = r.alerts[i - 1];
    const b = r.alerts[i];
    if (b.score > a.score) p.push(`${b.market_name} (score ${b.score}) is ranked below ${a.market_name} (score ${a.score})`);
    else if (b.score === a.score && a.score > 0 && a.score < 1 && b.market_id < a.market_id) {
      p.push(`tie at score ${a.score}: ${a.market_name} should come after ${b.market_name} (lower market_id first)`);
    }
  }
  return p;
}
