import { useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useDataHealth, usePipelineRuns } from '../api/client';
import { lastMonths, RangeToggle, type Range } from '../components/RangeToggle';
import { ErrorBox, Loading } from '../components/Status';
import { formatDateTime, formatMonth, formatPct } from '../lib/format';

export function DataHealthPage() {
  const dh = useDataHealth();
  const runs = usePipelineRuns();
  const [range, setRange] = useState<Range>('3y');
  const recent = dh.data ? [...dh.data.months].reverse().slice(0, 24) : [];
  return (
    <div className="page">
      <section>
        <h2>Markets reporting each month</h2>
        {dh.isLoading && <Loading what="data health" />}
        {dh.error && <ErrorBox error={dh.error} what="data health" />}
        {dh.data && dh.data.months.length > 0 && (
          <>
            <figure className="chart">
              <div className="chart-head">
                <figcaption>Markets reporting, scored by the rule (fallback) and not scored</figcaption>
                <RangeToggle value={range} onChange={setRange} />
              </div>
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={lastMonths(dh.data.months, range).map((m) => ({ ...m, label: formatMonth(m.month) }))} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" minTickGap={40} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend verticalAlign="top" height={28} />
                  <Line dataKey="markets_reporting" name="Reporting" stroke="#111827" dot={false} isAnimationActive={false} />
                  <Line dataKey="fallback_count" name="Rule fallback" stroke="#d97706" dot={false} isAnimationActive={false} />
                  <Line dataKey="not_scored_count" name="Not scored" stroke="#7c3aed" dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </figure>
            <div className="table-wrap">
            <table className="table">
              <caption>Last 24 months, newest first</caption>
              <thead>
                <tr>
                  <th scope="col">Month</th>
                  <th scope="col" className="num">Reporting</th>
                  <th scope="col" className="num">K</th>
                  <th scope="col" className="num">Rule fallback</th>
                  <th scope="col" className="num">Missing a lag</th>
                  <th scope="col" className="num">Not scored</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((m) => (
                  <tr key={m.month}>
                    <td>{formatMonth(m.month)}</td>
                    <td className="num">{m.markets_reporting}</td>
                    <td className="num">{m.k}</td>
                    <td className="num">
                      {m.fallback_count} ({formatPct(m.fallback_rate)})
                    </td>
                    <td className="num">{m.missing_lag_count}</td>
                    <td className="num">{m.not_scored_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          </>
        )}
      </section>

      <section>
        <h2>Pipeline runs</h2>
        {runs.isLoading && <Loading what="pipeline runs" />}
        {runs.error && <ErrorBox error={runs.error} what="pipeline runs" />}
        {runs.data && (
          <div className="table-wrap">
            <table className="table">
            <caption>Newest first</caption>
            <thead>
              <tr>
                <th scope="col">Run</th>
                <th scope="col">Month</th>
                <th scope="col">Step</th>
                <th scope="col">Trigger</th>
                <th scope="col">Status</th>
                <th scope="col">Started</th>
                <th scope="col">Error</th>
              </tr>
            </thead>
            <tbody>
              {runs.data.pipeline_runs.map((r) => (
                <tr key={r.pipeline_run_id}>
                  <td className="num">{r.pipeline_run_id}</td>
                  <td>{formatMonth(r.month)}</td>
                  <td>{r.step}</td>
                  <td>{r.trigger}</td>
                  <td>
                    <span className={`badge ${r.status}`}>{r.status}</span>
                  </td>
                  <td>{formatDateTime(r.started_at)}</td>
                  <td className="muted">{r.error ?? ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
            </div>
        )}
      </section>
    </div>
  );
}
