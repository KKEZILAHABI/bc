const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "2026-09" -> "Sep 2026" (string slicing, so no time-zone shifts). */
export function formatMonth(m: string): string {
  const [y, mm] = m.split('-');
  return `${MONTHS.at(Number(mm) - 1) ?? mm} ${y}`;
}

export const formatScore = (s: number) => s.toFixed(2);

export function formatPct(x: number | null, digits = 0): string {
  if (x === null || Number.isNaN(x)) return '–';
  return `${(x * 100).toFixed(digits)}%`;
}

export function formatChange(x: number | null): string {
  if (x === null) return '–';
  const sign = x > 0 ? '+' : '';
  return `${sign}${(x * 100).toFixed(1)}%`;
}

export const formatKes = (x: number | null) => (x === null ? '–' : `KES ${x.toFixed(2)}`);

export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString('en-KE', { dateStyle: 'medium', timeStyle: 'short' });
}
