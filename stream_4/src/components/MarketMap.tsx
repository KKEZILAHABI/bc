import type { Alert, Market, NotScored } from '../api/types';
import { BOUNDS, KENYA_OUTLINE } from '../lib/kenya';

const SCALE = 30; // SVG units per degree
const W = (BOUNDS.east - BOUNDS.west) * SCALE;
const H = (BOUNDS.north - BOUNDS.south) * SCALE;
const x = (lon: number) => (lon - BOUNDS.west) * SCALE;
const y = (lat: number) => (BOUNDS.north - lat) * SCALE;
const OUTLINE = KENYA_OUTLINE.map(([lon, lat], i) => `${i ? 'L' : 'M'}${x(lon).toFixed(1)},${y(lat).toFixed(1)}`).join('') + 'Z';

type Props = {
  alerts: Alert[];
  notScored: NotScored[];
  markets: Market[];
  onOpenMarket: (id: number) => void;
};

/** Where this month's alerts are. Alerts are numbered red dots; not-scored markets are hollow amber rings. */
export function MarketMap({ alerts, notScored, markets, onOpenMarket }: Props) {
  const byId = new Map(markets.map((m) => [m.market_id, m]));
  const alerted = new Set(alerts.map((a) => a.market_id));
  const unscored = notScored.filter((u) => byId.has(u.market_id));
  const unscoredIds = new Set(unscored.map((u) => u.market_id));
  const others = markets.filter((m) => !alerted.has(m.market_id) && !unscoredIds.has(m.market_id));

  const point = (id: number, cx: number, cy: number, label: string, child: React.ReactNode) => (
    <g
      key={id}
      className="map-point"
      role="button"
      tabIndex={0}
      aria-label={label}
      onClick={() => onOpenMarket(id)}
      onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && onOpenMarket(id)}
      transform={`translate(${cx.toFixed(1)},${cy.toFixed(1)})`}
    >
      <title>{label}</title>
      {child}
    </g>
  );

  return (
    <figure className="map">
      <svg viewBox={`0 0 ${W.toFixed(0)} ${H.toFixed(0)}`} role="group" aria-label="Map of Kenya with this month's alerts">
        <path d={OUTLINE} className="map-land" />
        {others.map((m) => (
          <circle key={m.market_id} cx={x(m.longitude)} cy={y(m.latitude)} r={3} className="map-other">
            <title>{m.name}: no alert</title>
          </circle>
        ))}
        {unscored.map((u) => {
          const m = byId.get(u.market_id)!;
          return point(u.market_id, x(m.longitude), y(m.latitude), `${u.market_name}: not scored`, <circle r={6} className="map-unscored" />);
        })}
        {[...alerts].reverse().map((a) =>
          point(
            a.market_id,
            x(a.longitude),
            y(a.latitude),
            `Alert ${a.rank}: ${a.market_name}`,
            <>
              <circle r={9} className="map-alert" />
              <text className="map-rank" textAnchor="middle" dy="0.35em">
                {a.rank}
              </text>
            </>,
          ),
        )}
      </svg>
      <figcaption className="map-legend">
        <span><i className="key key-alert" /> Alert (number = rank)</span>
        <span><i className="key key-unscored" /> Not scored</span>
        <span><i className="key key-other" /> No alert</span>
      </figcaption>
    </figure>
  );
}
