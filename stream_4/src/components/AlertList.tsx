import type { Alert } from '../api/types';
import { ScoreBar, SourceBadge } from './Status';

/** This month's alerts as cards, rank first. */
export function AlertList({ alerts, label, onOpenMarket }: { alerts: Alert[]; label: string; onOpenMarket: (id: number) => void }) {
  return (
    <ol className="alert-cards" aria-label={label}>
      {alerts.map((a) => (
        <li key={a.market_id} className="alert-card">
          <span className="alert-rank" aria-label={`Rank ${a.rank}`}>
            {a.rank}
          </span>
          <div className="alert-body">
            <button className="link alert-name" onClick={() => onOpenMarket(a.market_id)}>
              {a.market_name}
            </button>
            <div className="alert-meta">
              <ScoreBar score={a.score} />
              <SourceBadge source={a.source} />
              <span className="muted">KES {a.price_kes_per_kg.toFixed(2)}/kg</span>
            </div>
          </div>
          <button className="link small" onClick={() => onOpenMarket(a.market_id)}>
            Price history →
          </button>
        </li>
      ))}
    </ol>
  );
}
