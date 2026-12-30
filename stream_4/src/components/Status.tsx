import type { ReactNode } from 'react';
import { ApiError } from '../api/client';
import type { AlertsResponse, NotScoredReason, OutcomeStatus, Source } from '../api/types';

export function ErrorBox({ error, what }: { error: unknown; what: string }) {
  const msg =
    error instanceof ApiError
      ? `${error.message}${error.code !== 'unknown' && error.code !== 'network_error' ? ` (${error.code})` : ''}`
      : error instanceof Error
        ? error.message
        : String(error);
  return (
    <div className="error" role="alert">
      Could not load {what}. {msg}
    </div>
  );
}

export const Loading = ({ what }: { what: string }) => <p className="muted">Loading {what}…</p>;

export function SourceBadge({ source }: { source: Source }) {
  return source === 'model' ? (
    <span className="badge model" title="Scored by the XGBoost model">
      Model
    </span>
  ) : (
    <span className="badge rule" title="Ranked by the 3-month price change rule">
      Rule
    </span>
  );
}

const OUTCOME: Record<OutcomeStatus, { label: string; cls: string; title: string }> = {
  pending: { label: 'Pending', cls: 'pending', title: 'The next 3 months are not published yet' },
  spike: { label: 'Spike', cls: 'spiked', title: 'Price rose 15% or more within 3 months' },
  no_spike: { label: 'No spike', cls: 'nospike', title: 'Price did not rise 15% within 3 months' },
  no_data: {
    label: 'No data to judge',
    cls: 'nodata',
    title: 'The 3 months passed but the market published no price, so this alert can never be judged',
  },
};

export function OutcomeBadge({ status }: { status: OutcomeStatus }) {
  const o = OUTCOME[status];
  return (
    <span className={`badge ${o.cls}`} title={o.title}>
      {o.label}
    </span>
  );
}

export const NOT_SCORED_REASON: Record<NotScoredReason, string> = {
  no_price_3_months_ago: 'No price 3 months ago',
  no_price_history: 'No recent price history',
};

export const UnderEvaluation = () => (
  <span className="badge evaluating" title="The model has not been shown to beat the simple 3-month rule">
    Under evaluation
  </span>
);

export function ScoreBar({ score }: { score: number }) {
  return (
    <span className="scorebar" aria-label={`Risk score ${score.toFixed(2)}`}>
      <span className="scorebar-fill" style={{ width: `${Math.round(score * 100)}%` }} />
      <span className="scorebar-text">{score.toFixed(2)}</span>
    </span>
  );
}

export function Notice({ tone, children }: { tone: 'danger' | 'info' | 'warn'; children: ReactNode }) {
  return (
    <div className={`notice ${tone}`} role={tone === 'danger' ? 'alert' : 'note'}>
      {children}
    </div>
  );
}

export function Stat({ label, value, warn, muted }: { label: string; value: ReactNode; warn?: boolean; muted?: boolean }) {
  return (
    <div className={`stat${warn ? ' warn' : ''}${muted ? ' muted' : ''}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
    </div>
  );
}

/** What is ranking the markets: the model (under evaluation), the rule alone, or the stub. */
export function ModelBadge({ model }: { model: AlertsResponse['model'] }) {
  if (model === 'rule_3m') {
    return (
      <span className="badge rule" title="No trained model is active; the 3-month price change rule ranks the markets">
        Rule only
      </span>
    );
  }
  if (model === 'stub') return <span className="badge failed">Stub</span>;
  return <UnderEvaluation />;
}
