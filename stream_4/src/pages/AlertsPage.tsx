import { useState } from 'react';
import { ApiError, useAlerts, useMarkets } from '../api/client';
import { RULE_VERSION_ID, type AlertsResponse } from '../api/types';
import { AlertList } from '../components/AlertList';
import { MarketMap } from '../components/MarketMap';
import { ErrorBox, Loading, NOT_SCORED_REASON, Notice } from '../components/Status';
import { checkAlerts } from '../lib/checks';
import { formatMonth } from '../lib/format';

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`;

export function AlertsPage({ month, onOpenMarket }: { month?: string; onOpenMarket: (id: number) => void }) {
  const [compare, setCompare] = useState(false);
  const live = useAlerts(month);
  const markets = useMarkets();

  if (live.isLoading) return <Loading what="alerts" />;
  if (live.error) {
    if (live.error instanceof ApiError && live.error.code === 'month_not_scored') {
      return <p className="empty">{month ? formatMonth(month) : 'This month'} has prices but has not been scored.</p>;
    }
    return <ErrorBox error={live.error} what="alerts" />;
  }
  const r = live.data;
  if (!r) return null;
  const canCompare = r.model_version_id !== RULE_VERSION_ID;

  return (
    <div className="page">
      <ContractBanner r={r} />
      {r.is_stub && (
        <Notice tone="danger">
          <strong>Stub output.</strong> These alerts were made by the Stream 3 stand-in, not the real model. Do not use
          them, and do not demo with them.
        </Notice>
      )}
      {r.model === 'rule_3m' && (
        <Notice tone="info">
          <strong>No trained model is active.</strong> The 3-month price change rule ({r.model_version_id}) ranks the
          markets.
        </Notice>
      )}
      {r.replayed && (
        <Notice tone="info">
          <strong>Replayed.</strong> This list was computed afterwards from old data. It was not a live warning in{' '}
          {formatMonth(r.month)}.
        </Notice>
      )}

      <div className="summary">
        <h2>
          {r.alerts_shown === 0
            ? `No alerts in ${formatMonth(r.month)}`
            : `Follow up ${r.alerts_shown === 1 ? 'this market' : `these ${r.alerts_shown} markets`} in ${formatMonth(r.month)}`}
        </h2>
        <p className="muted">
          {plural(r.markets_reporting, 'market')} reported a price, so K = min(5, {r.markets_reporting}) = {r.k}.
          {r.alerts_shown < r.k && ` ${plural(r.k - r.alerts_shown, 'slot')} stayed empty because not every market could be scored.`}{' '}
          {r.markets_reporting <= 5 && r.markets_reporting > 0 && 'With 5 or fewer markets reporting, every scored market becomes an alert. '}
          The risk score compares markets; it is not a probability.
        </p>
      </div>

      {r.alerts.some((a) => a.source === 'rule' && a.score === 0) && (
        <p className="muted">
          A rule score of 0.00 means the price did not rise over the last 3 months (scores are cut off at 0). The
          market keeps its place in the ranking.
        </p>
      )}

      {canCompare && (
        <label className="checkbox">
          <input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} />
          Compare with the 3-month rule ({RULE_VERSION_ID})
        </label>
      )}

      {compare ? (
        <div className="compare">
          <AlertListOrEmpty alerts={r.alerts} label={`Alerts, ${r.model_version_id}`} onOpenMarket={onOpenMarket} />
          <RuleList month={r.month} onOpenMarket={onOpenMarket} />
        </div>
      ) : (
        <div className="alerts-layout">
          <AlertListOrEmpty alerts={r.alerts} label={`Alerts, ${r.model_version_id}`} onOpenMarket={onOpenMarket} />
          {markets.data && (
            <MarketMap alerts={r.alerts} notScored={r.not_scored} markets={markets.data.markets} onOpenMarket={onOpenMarket} />
          )}
        </div>
      )}

      {r.not_scored.length > 0 && (
        <section className="unscored" aria-label="Markets not scored">
          <h3>Not scored: missing data ({r.not_scored.length})</h3>
          <p className="muted">
            These markets reported a price but lack the price history needed for a score. They count towards K, but
            they are not ranked, and not scored does not mean "no spike". Check them by hand.
          </p>
          <ul>
            {r.not_scored.map((u) => (
              <li key={u.market_id}>
                <button className="link" onClick={() => onOpenMarket(u.market_id)}>
                  {u.market_name}
                </button>
                <span className="muted"> – {NOT_SCORED_REASON[u.reason]}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function RuleList({ month, onOpenMarket }: { month: string; onOpenMarket: (id: number) => void }) {
  const rule = useAlerts(month, RULE_VERSION_ID);
  if (rule.isLoading) return <Loading what="the rule list" />;
  if (rule.error) return <ErrorBox error={rule.error} what="the rule list" />;
  if (!rule.data) return null;
  return rule.data.alerts.length > 0 ? (
    <AlertList alerts={rule.data.alerts} label="3-month rule, same month" onOpenMarket={onOpenMarket} />
  ) : (
    <p className="empty">The rule could not score any market this month.</p>
  );
}

function AlertListOrEmpty({ alerts, label, onOpenMarket }: { alerts: AlertsResponse['alerts']; label: string; onOpenMarket: (id: number) => void }) {
  return alerts.length > 0 ? (
    <div>
      <h3 className="list-title">{label}</h3>
      <AlertList alerts={alerts} label={label} onOpenMarket={onOpenMarket} />
    </div>
  ) : (
    <p className="empty">No market could be scored this month.</p>
  );
}

function ContractBanner({ r }: { r: AlertsResponse }) {
  const problems = checkAlerts(r);
  if (problems.length === 0) return null;
  return (
    <Notice tone="danger">
      <strong>The API response breaks the contract:</strong>
      <ul>
        {problems.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ul>
    </Notice>
  );
}
