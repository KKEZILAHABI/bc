export type Range = '3y' | 'all';

/** Charts open on the last 3 years; "All years" shows everything since 2006. */
export function RangeToggle({ value, onChange }: { value: Range; onChange: (r: Range) => void }) {
  return (
    <div className="segmented" role="group" aria-label="Time range">
      {(['3y', 'all'] as const).map((r) => (
        <button key={r} aria-pressed={value === r} className={value === r ? 'on' : ''} onClick={() => onChange(r)}>
          {r === '3y' ? 'Last 3 years' : 'All years'}
        </button>
      ))}
    </div>
  );
}

export const lastMonths = <T,>(rows: T[], range: Range, n = 36) => (range === 'all' ? rows : rows.slice(-n));
