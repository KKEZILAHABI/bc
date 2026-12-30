import { useEvaluation, useModelVersions } from '../api/client';
import type { MetricValue } from '../api/types';
import { ErrorBox, Loading, Notice, UnderEvaluation } from '../components/Status';
import { formatDateTime } from '../lib/format';

/** Turns [window_label, metric, value] rows into one row per metric, one column per window. */
export function pivot(results: MetricValue[]) {
  const windows = [...new Set(results.map((r) => r.window_label))];
  const metrics = [...new Set(results.map((r) => r.metric))];
  const cell = new Map(results.map((r) => [`${r.metric}|${r.window_label}`, r.value]));
  return { windows, metrics, value: (m: string, w: string) => cell.get(`${m}|${w}`) ?? null };
}

const fmt = (v: number | null) => (v === null ? '–' : Number.isInteger(v) ? String(v) : v.toFixed(3));

export function EvaluationPage() {
  const ev = useEvaluation();
  const mv = useModelVersions();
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
      </section>
    </div>
  );
}

function Metrics({ id, results }: { id: string; results: MetricValue[] }) {
  if (results.length === 0) return <p className="empty">No evaluation results for {id} yet.</p>;
  const p = pivot(results);
  return (
    <table className="table">
      <caption>
        Version <span className="mono">{id}</span>
      </caption>
      <thead>
        <tr>
          <th scope="col">Metric</th>
          {p.windows.map((w) => (
            <th key={w} scope="col" className="num">
              {w}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {p.metrics.map((m) => (
          <tr key={m}>
            <td className="mono">{m}</td>
            {p.windows.map((w) => (
              <td key={w} className="num">
                {fmt(p.value(m, w))}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
