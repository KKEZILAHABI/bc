import { useAlerts, useHealth } from '../api/client';
import { formatMonth } from '../lib/format';
import { ModelBadge, Stat } from './Status';

/** Status bar fields come from /alerts (contract 5: "for the status bar") and /health. */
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
  const h = health.data;
  return (
    <section className="health" aria-label="Status">
      <Stat label="Latest data month" value={h?.latest_data_month ? formatMonth(h.latest_data_month) : '–'} />
      <Stat label="Month shown" value={a ? formatMonth(a.month) : '–'} />
      <Stat label="Markets reporting" value={a ? String(a.markets_reporting) : '–'} />
      <Stat label="K" value={a ? String(a.k) : '–'} />
      <Stat label="Alerts shown" value={a ? String(a.alerts_shown) : '–'} warn={!!a && a.alerts_shown < a.k} />
      <Stat label="Not scored" value={a ? String(a.not_scored_count) : '–'} warn={!!a && a.not_scored_count > 0} />
      <Stat label="Model" value={a ? <ModelBadge model={a.model} /> : '–'} />
      <Stat label="Active version" value={<span className="mono">{h?.active_model_version_id ?? 'none'}</span>} muted />
    </section>
  );
}
