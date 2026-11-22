/** Round tick values covering [lo, hi], about `count` of them, on a 1, 2, 2.5 or 5 step. */
export function niceTicks(lo: number, hi: number, count = 4): number[] {
  if (!(hi > lo)) return [lo]
  const raw = (hi - lo) / count
  const mag = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? 10 * mag
  const start = Math.floor(lo / step + 1e-9) * step
  const ticks: number[] = []
  for (let v = start; v <= hi + step * 1e-6; v += step) ticks.push(Number(v.toFixed(10)))
  if (ticks[ticks.length - 1] < hi - 1e-9) ticks.push(Number((start + ticks.length * step).toFixed(10)))
  return ticks
}

/** A y domain for values, padded and snapped to round ticks. */
export function domainFor(values: number[], count = 4): { domain: [number, number]; ticks: number[] } {
  const lo = Math.min(...values)
  const hi = Math.max(...values)
  const pad = (hi - lo) * 0.08 || 0.01
  const ticks = niceTicks(lo - pad, hi + pad, count)
  return { domain: [ticks[0], ticks[ticks.length - 1]], ticks }
}

/** A symmetric domain around zero for differences. */
export function symmetricDomain(values: number[]): { domain: [number, number]; ticks: number[] } {
  const m = Math.max(...values.map(Math.abs), 1e-3)
  const t = niceTicks(0, m * 1.05, 2)
  const top = t[t.length - 1]
  const ticks = [...t.slice(1).map((v) => -v).reverse(), ...t]
  return { domain: [-top, top], ticks }
}
