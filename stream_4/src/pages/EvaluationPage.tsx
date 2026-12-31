import { useEvaluation, useHealth, useModelVersions } from '../api/client';
import type { MetricValue } from '../api/types';
import { ErrorBox, Loading, Notice, UnderEvaluation } from '../components/Status';
import { formatDateTime, formatMonth } from '../lib/format';
import { formatMetric, METRICS, metricOrder, windowLabel } from '../lib/metrics';

/** Turns [window_label, metric, value] rows into one row per metric, one column per window. */
export function pivot(results: MetricValue[]) {
  const windows = [...new Set(results.map((r) => r.window_label))];
  const metrics = [...new Set(results.map((r) => r.metric))];
  const cell = new Map(results.map((r) => [`${r.metric}|${r.window_label}`, r.value]));
  return { windows, metrics, value: (m: string, w: string) => cell.get(`${m}|${w}`) ?? null };
}


export function EvaluationPage() {
  const ev = useEvaluation();
  const mv = useModelVersions();
  const health = useHealth();
  return (
    <div className="page">
      <Notice tone="warn">
        <UnderEvaluation /> The model has not been shown to beat the simple 3-month rule. The figures below come from the
        pipeline's evaluation step; the dashboard only displays them.
      </Notice>

      <section>
        <h2>Evaluation of the active model</h2>
        {ev.isLoading && <Loading what="evaluation" />}
        {ev.error && <ErrorBox error={ev.error} what="evaluation" />}
        {ev.data && <Metrics id={ev.data.model_version_id} results={ev.data.results} />}
      </section>

      <section>
        <h2>Model versions</h2>
        <div className="table-wrap">
        {mv.isLoading && <Loading what="model versions" />}
        {mv.error && <ErrorBox error={mv.error} what="model versions" />}
        {mv.data && (
          <table className="table">
            <caption>Newest first</caption>
            <thead>
              <tr>
                <th scope="col">Version</th>
                <th scope="col">Model</th>
                <th scope="col">Status</th>
                <th scope="col">Created</th>
                <th scope="col">Training window</th>
                <th scope="col">Git</th>
              </tr>
            </thead>
            <tbody>
              {mv.data.model_versions.map((v) => (
                <tr key={v.model_version_id}>
                  <td className="mono">{v.model_version_id}</td>
                  <td>{v.model}</td>
                  <td>
                    <span className={`badge ${v.status}`}>{v.status}</span>
                  </td>
                  <td>{formatDateTime(v.created_at)}</td>
                  <td>{v.training_window ?? '–'}</td>
                  <td className="mono">{v.git_sha?.slice(0, 8) ?? '–'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        </div>
      </section>

      <section aria-label="System details">
        <h2>System details</h2>
        <div className="health">
          <Detail label="Latest data month" value={health.data?.latest_data_month ? formatMonth(health.data.latest_data_month) : '–'} />
          <Detail label="Active model version" value={<span className="mono">{health.data?.active_model_version_id ?? 'none'}</span>} />
          <Detail label="Database" value={health.data?.database ?? '–'} />
        </div>
      </section>
    </div>
  );
}

const Detail = ({ label, value }: { label: string; value: React.ReactNode }) => (
  <div className="stat">
    <span className="stat-label">{label}</span>
    <span className="stat-value">{value}</span>
  </div>
);

/** One sentence from the newest matured 12-month window, if it has the numbers. */
function Headline({ results }: { results: MetricValue[] }) {
  const w = results.map((r) => r.window_label).filter((l) => l.startsWith('matured_12m_to_') && !l.endsWith('_febmar') && !l.endsWith('_rest')).sort().at(-1);
  if (!w) return null;
  const get = (m: string) => results.find((r) => r.window_label === w && r.metric === m)?.value ?? null;
  const p = get('precision_at_k');
  const base = get('base_rate');
  const lift = get('lift_over_rule');
  if (p === null || base === null) return null;
  return (
    <p className="headline">
      Over the {windowLabel(w)}, <strong>{formatMetric('precision_at_k', p)}</strong> of the judged alerts
      spiked, against <strong>{formatMetric('base_rate', base)}</strong> for a market picked at random.
      {lift !== null &&
        (lift > 0
          ? ` The model beat the 3-month rule by ${formatMetric('lift_over_rule', lift).replace('+', '')}.`
          : lift < 0
            ? ` The 3-month rule did better, by ${formatMetric('lift_over_rule', -lift)}.`
            : ' The model and the 3-month rule did equally well.')}
    </p>
  );
}

function Metrics({ id, results }: { id: string; results: MetricValue[] }) {
  if (results.length === 0) return <p className="empty">No evaluation results for {id} yet.</p>;
  const p = pivot(results);
  return (
    <>
      <Headline results={results} />
      <div className="table-wrap">
        <table className="table">
          <caption>
            Version <span className="mono">{id}</span>
          </caption>
          <thead>
            <tr>
              <th scope="col">Measure</th>
              {p.windows.map((w) => (
                <th key={w} scope="col" className="num" title={w}>
                  {windowLabel(w)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {metricOrder(p.metrics).map((m) => (
              <tr key={m}>
                <td>
                  <div className="metric-name">{METRICS[m]?.label ?? m}</div>
                  {METRICS[m]?.help && <div className="metric-help">{METRICS[m].help}</div>}
                </td>
                {p.windows.map((w) => (
                  <td key={w} className="num">
                    {formatMetric(m, p.value(m, w))}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
