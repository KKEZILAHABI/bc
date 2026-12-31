import { useAlerts, useHealth } from '../api/client';
import { formatMonth } from '../lib/format';
import { ModelBadge, Stat } from './Status';

/**
 * The four numbers an officer needs, from /alerts (contract 5: "for the status bar").
 * Technical details (latest data month, active version) are on the Evaluation tab.
 */
export function StatusBar({ month }: { month?: string }) {
  const health = useHealth();
  const alerts = useAlerts(month);
  if (health.error) {
    return (
      <div className="error" role="alert">
        The API is not reachable, or its database is down.
      </div>
    );
  }
  const a = alerts.data;
  return (
    <section className="health" aria-label="Status">
      <Stat label="Month shown" value={a ? formatMonth(a.month) : '–'} />
      <Stat label="Markets reporting" value={a ? String(a.markets_reporting) : '–'} />
      <Stat
        label="Alerts shown"
        value={a ? `${a.alerts_shown} of ${a.k}` : '–'}
        warn={!!a && a.alerts_shown < a.k}
      />
      <Stat label="Not scored" value={a ? String(a.not_scored_count) : '–'} warn={!!a && a.not_scored_count > 0} />
      <div className="status-model">{a && <ModelBadge model={a.model} />}</div>
    </section>
  );
}
