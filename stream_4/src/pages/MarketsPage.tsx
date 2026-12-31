import { useState } from 'react';
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAccuracy, useMarketPrices, useMarkets } from '../api/client';
import { lastMonths, RangeToggle, type Range } from '../components/RangeToggle';
import { ErrorBox, Loading, OutcomeBadge } from '../components/Status';
import { formatMonth } from '../lib/format';

export function MarketsPage({ marketId, onSelect }: { marketId: number | null; onSelect: (id: number) => void }) {
  const markets = useMarkets();
  const prices = useMarketPrices(marketId);
  const past = useAccuracy(12);
  const [range, setRange] = useState<Range>('3y');
  const reported = prices.data?.prices.filter((p) => p.price_kes_per_kg !== null).length ?? 0;
  const shownPrices = prices.data ? lastMonths(prices.data.prices, range) : [];
  const shownMonths = new Set(shownPrices.map((p) => p.month));
  const alerted = (past.data?.rows ?? []).filter((r) => r.market_id === marketId);

  return (
    <div className="page">
      {markets.isLoading && <Loading what="markets" />}
      {markets.error && <ErrorBox error={markets.error} what="markets" />}
      {markets.data && (
        <label className="month-picker">
          Market
          <select value={marketId ?? ''} onChange={(e) => onSelect(Number(e.target.value))}>
            <option value="" disabled>
              Choose a market
            </option>
            {markets.data.markets.map((m) => (
              <option key={m.market_id} value={m.market_id}>
                {m.name}
              </option>
            ))}
          </select>
        </label>
      )}

      {marketId === null && <p className="empty">Choose a market, or click one in an alert list.</p>}
      {prices.isLoading && <Loading what="prices" />}
      {prices.error ? <ErrorBox error={prices.error} what="prices" /> : null}
      {prices.data && (
        <>
          <div className="summary">
            <h2>{prices.data.name}</h2>
            <p className="muted">
              {reported} of {prices.data.prices.length} months have a price. Gaps in the line are months without one.
            </p>
          </div>
          <figure className="chart">
            <div className="chart-head">
              <figcaption>
                Wholesale maize price, {prices.data.unit}
                {alerted.length > 0 && <span className="muted"> · red dashed lines: months this market was on the alert list</span>}
              </figcaption>
              <RangeToggle value={range} onChange={setRange} />
            </div>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={shownPrices.map((p) => ({ ...p, label: formatMonth(p.month) }))} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" minTickGap={40} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v) => [`${Number(v).toFixed(2)} KES/kg`, 'Price']} />
                {alerted
                  .filter((a) => shownMonths.has(a.month))
                  .map((a) => (
                    <ReferenceLine key={a.month} x={formatMonth(a.month)} stroke="#dc2626" strokeDasharray="4 3" />
                  ))}
                <Line type="linear" dataKey="price_kes_per_kg" stroke="#111827" dot={false} connectNulls={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </figure>
          {alerted.length > 0 && (
            <section aria-label="Recent alerts for this market">
              <h3>Alerts for this market in the last 12 months</h3>
              <ul className="plain">
                {alerted.map((a) => (
                  <li key={a.month}>
                    {formatMonth(a.month)}: rank {a.rank} <OutcomeBadge status={a.status} />
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}

      {markets.data && (
        <div className="table-wrap">
        <table className="table">
          <caption>All {markets.data.markets.length} linked wholesale markets</caption>
          <thead>
            <tr>
              <th scope="col">Market</th>
              <th scope="col">First month</th>
              <th scope="col">Last month</th>
              <th scope="col" className="num">Months reported</th>
            </tr>
          </thead>
          <tbody>
            {markets.data.markets.map((m) => (
              <tr key={m.market_id}>
                <td>
                  <button className="link" onClick={() => onSelect(m.market_id)}>
                    {m.name}
                  </button>
                </td>
                <td>{formatMonth(m.first_month)}</td>
                <td>{formatMonth(m.last_month)}</td>
                <td className="num">{m.months_reported}</td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}
    </div>
  );
}
