import type { Alert } from '../api/types';
import { ScoreBar, SourceBadge } from './Status';

export function AlertTable({ alerts, caption, onOpenMarket }: { alerts: Alert[]; caption: string; onOpenMarket: (id: number) => void }) {
  return (
    <table className="table">
      <caption>{caption}</caption>
      <thead>
        <tr>
          <th scope="col">Rank</th>
          <th scope="col">Market</th>
          <th scope="col">Risk score</th>
          <th scope="col">Scored by</th>
          <th scope="col" className="num">Price (KES/kg)</th>
        </tr>
      </thead>
      <tbody>
        {alerts.map((a) => (
          <tr key={a.market_id}>
            <td className="rank">{a.rank}</td>
            <td>
              <button className="link" onClick={() => onOpenMarket(a.market_id)}>
                {a.market_name}
              </button>
            </td>
            <td>
              <ScoreBar score={a.score} />
            </td>
            <td>
              <SourceBadge source={a.source} />
            </td>
            <td className="num">{a.price_kes_per_kg.toFixed(2)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
