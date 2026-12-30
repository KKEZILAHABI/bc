import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useMarketPrices, useMarkets } from '../api/client';
import { ErrorBox, Loading } from '../components/Status';
import { formatMonth } from '../lib/format';

export function MarketsPage({ marketId, onSelect }: { marketId: number | null; onSelect: (id: number) => void }) {
  const markets = useMarkets();
  const prices = useMarketPrices(marketId);
  const reported = prices.data?.prices.filter((p) => p.price_kes_per_kg !== null).length ?? 0;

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
            <figcaption>Wholesale maize price, {prices.data.unit}</figcaption>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={prices.data.prices.map((p) => ({ ...p, label: formatMonth(p.month) }))} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" minTickGap={40} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v) => [`${Number(v).toFixed(2)} KES/kg`, 'Price']} />
                <Line type="linear" dataKey="price_kes_per_kg" stroke="#111827" dot={false} connectNulls={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </figure>
        </>
      )}

      {markets.data && (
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
      )}
    </div>
  );
}
