import { useMemo, useState } from 'react';
import { useAlerts, useDataHealth } from './api/client';
import { StatusBar } from './components/StatusBar';
import { AlertsPage } from './pages/AlertsPage';
import { PastAlertsPage } from './pages/PastAlertsPage';
import { EvaluationPage } from './pages/EvaluationPage';
import { MarketsPage } from './pages/MarketsPage';
import { DataHealthPage } from './pages/DataHealthPage';
import { formatMonth } from './lib/format';

const TABS = [
  ['alerts', 'This month'],
  ['past', 'Past alerts'],
  ['evaluation', 'Evaluation'],
  ['markets', 'Markets'],
  ['health', 'Data health'],
] as const;
type Tab = (typeof TABS)[number][0];

export default function App() {
  const [tab, setTab] = useState<Tab>('alerts');
  const [month, setMonth] = useState<string | undefined>(undefined); // undefined = newest scored month
  const [marketId, setMarketId] = useState<number | null>(null);
  const health = useDataHealth();
  const shown = useAlerts(month).data?.month ?? month;

  // Months with at least one price, newest first. A month may still be unscored (API 404 month_not_scored).
  const months = useMemo(
    () => (health.data?.months ?? []).filter((m) => m.markets_reporting > 0).map((m) => m.month).reverse(),
    [health.data],
  );

  // months is newest first, so "older" is the next index.
  const i = shown ? months.indexOf(shown) : -1;
  const older = i >= 0 ? months[i + 1] : undefined;
  const newer = i > 0 ? months[i - 1] : undefined;

  const openMarket = (id: number) => {
    setMarketId(id);
    setTab('markets');
  };

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>Maize spike warning</h1>
          <p className="subtitle">Kenyan wholesale maize markets most at risk of a 15% price rise within 3 months</p>
        </div>
        {tab === 'alerts' && (
          <div className="month-nav">
            <button className="step" onClick={() => older && setMonth(older)} disabled={!older} aria-label="Previous month">
              ‹
            </button>
            <label className="month-picker">
              <span className="sr-only">Month</span>
              <select aria-label="Month" value={month ?? ''} onChange={(e) => setMonth(e.target.value || undefined)}>
                <option value="">Newest scored month</option>
                {months.map((m) => (
                  <option key={m} value={m}>
                    {formatMonth(m)}
                  </option>
                ))}
              </select>
            </label>
            <button className="step" onClick={() => newer && setMonth(newer)} disabled={!newer} aria-label="Next month">
              ›
            </button>
          </div>
        )}
      </header>

      <StatusBar month={month} />

      <nav className="tabs" role="tablist">
        {TABS.map(([key, label]) => (
          <button key={key} role="tab" aria-selected={tab === key} className={tab === key ? 'tab active' : 'tab'} onClick={() => setTab(key)}>
            {label}
          </button>
        ))}
      </nav>

      <main>
        {tab === 'alerts' && <AlertsPage month={month} onOpenMarket={openMarket} />}
        {tab === 'past' && <PastAlertsPage onOpenMarket={openMarket} />}
        {tab === 'evaluation' && <EvaluationPage />}
        {tab === 'markets' && <MarketsPage marketId={marketId} onSelect={setMarketId} />}
        {tab === 'health' && <DataHealthPage />}
      </main>

      <footer className="footer">
        Data: World Food Programme, Kenya food prices (HDX, CC BY-IGO). The risk score is not a probability; use it
        only to compare markets. The model is under evaluation: it has not been shown to beat the simple 3-month rule.
      </footer>
    </div>
  );
}
