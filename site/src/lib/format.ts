import type { MetricId } from './results'

const MINUS = '−'

/** A metric value as the page shows it: AUC and log loss to 3 decimals, accuracy as a percent to 1 decimal. */
export function fmt(v: number, metric: MetricId): string {
  const s = metric === 'accuracy' ? `${(100 * v).toFixed(1)}%` : v.toFixed(3)
  return s.replace('-', MINUS)
}

/** A difference: signed, same precision ("+0.012", "−0.034"; accuracy in points). */
export function fmtDiff(v: number, metric: MetricId): string {
  const s = metric === 'accuracy' ? `${Math.abs(100 * v).toFixed(1)} pt` : Math.abs(v).toFixed(3)
  if (Number(s.replace(' pt', '')) === 0) return metric === 'accuracy' ? '0.0 pt' : '0.000'
  return `${v < 0 ? MINUS : '+'}${s}`
}

export function fmtInterval(lo: number, hi: number, metric: MetricId, diff = false): string {
  const f = diff ? (v: number) => fmtDiff(v, metric) : (v: number) => fmt(v, metric)
  return `[${f(lo)}, ${f(hi)}]`
}

/** 3223 -> "3,223" */
export const int = (n: number) => n.toLocaleString('en-US')

/** 0.567 -> "56.7%" */
export const share = (v: number) => `${(100 * v).toFixed(1)}%`

/** "2026-11-23" -> "23 November 2026" (fixed, independent of the reader's locale and time zone). */
export function longDate(iso: string): string {
  const [y, m, d] = iso.split('-').map(Number)
  const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
  return `${d} ${months[m - 1]} ${y}`
}

/** Position on the history axis: log2(k + 1), so k = 0 has a place on a log scale. */
export const xPos = (k: number) => Math.log2(k + 1)
