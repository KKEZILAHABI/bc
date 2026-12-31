import { useState } from 'react';
import { useAccuracy } from '../api/client';
import { ErrorBox, Loading, Notice, OutcomeBadge, SourceBadge } from '../components/Status';
import { formatMonth, formatPct } from '../lib/format';

const WINDOWS = [6, 7, 8, 9, 10, 11, 12];

export function PastAlertsPage({ onOpenMarket }: { onOpenMarket: (id: number) => void }) {
  const [window, setWindow] = useState(12);
  const q = useAccuracy(window);

  return (
    <div className="page">
      <div className="controls">
        <label className="month-picker">
          Matured months to cover
          <select value={window} onChange={(e) => setWindow(Number(e.target.value))}>
            {WINDOWS.map((w) => (
              <option key={w} value={w}>
                Last {w}
              </option>
            ))}
          </select>
        </label>
      </div>
      {q.isLoading && <Loading what="past alerts" />}
      {q.error && <ErrorBox error={q.error} what="past alerts" />}
      {q.data && <Body data={q.data} onOpenMarket={onOpenMarket} />}
    </div>
  );
}

function Body({ data, onOpenMarket }: { data: NonNullable<ReturnType<typeof useAccuracy>['data']>; onOpenMarket: (id: number) => void }) {
  const c = data.counts;
  const judged = c.spike + c.no_spike;
  const replayed = data.rows.filter((r) => r.replayed).length;
  if (data.rows.length === 0) return <p className="empty">No alerts in this range yet.</p>;
  return (
    <>
      <div className="summary">
        <h2>How past alerts turned out</h2>
        <p className="muted">
          {data.first_month ? formatMonth(data.first_month) : '–'} to {data.latest_month ? formatMonth(data.latest_month) : '–'}
          {data.last_matured_month && `; months up to ${formatMonth(data.last_matured_month)} can be judged`}. Each alert is
          judged on whether the price rose 15% or more within 3 months.
        </p>
      </div>

      <div className="tiles">
        <Tile label="Alerts" value={String(c.alerts)} note="in this range" />
        <Tile label="Spike" value={String(c.spike)} note={judged ? `${formatPct(c.spike / judged)} of ${judged} judged alerts` : 'none judged yet'} />
        <Tile label="No spike" value={String(c.no_spike)} note="judged" />
        <Tile label="Pending" value={String(c.pending)} note="next 3 months not published yet" />
        <Tile label="No data to judge" value={String(c.no_data)} note="no price in the 3 months after" />
      </div>
      {replayed > 0 && (
        <Notice tone="info">
          {replayed} of {data.rows.length} alerts are <strong>replayed</strong>: computed afterwards from old data, not live
          warnings.
        </Notice>
      )}

      <div className="table-wrap">
          <table className="table">
        <caption>Alerts, newest month first</caption>
        <thead>
          <tr>
            <th scope="col">Month</th>
            <th scope="col" className="num">Rank</th>
            <th scope="col">Market</th>
            <th scope="col" className="num">Risk score</th>
            <th scope="col">Scored by</th>
            <th scope="col">Outcome</th>
            <th scope="col"></th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={`${r.month}-${r.market_id}`}>
              <td>{formatMonth(r.month)}</td>
              <td className="num">{r.rank}</td>
              <td>
                <button className="link" onClick={() => onOpenMarket(r.market_id)}>
                  {r.market_name}
                </button>
              </td>
              <td className="num">{r.score.toFixed(2)}</td>
              <td>
                <SourceBadge source={r.source} />
              </td>
              <td>
                <OutcomeBadge status={r.status} />
              </td>
              <td>{r.replayed && <span className="badge replayed">Replayed</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
          </div>
    </>
  );
}

function Tile({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <div className="tile">
      <span className="tile-label">{label}</span>
      <span className="tile-value">{value}</span>
      <span className="tile-note">{note}</span>
    </div>
  );
}
