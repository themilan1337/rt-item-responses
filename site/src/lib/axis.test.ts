import { describe, expect, it } from 'vitest'
import { domainFor, niceTicks, symmetricDomain } from './axis'

describe('axis', () => {
  it('gives round ticks that cover the range', () => {
    const t = niceTicks(0.61, 0.79, 4)
    expect(t[0]).toBeLessThanOrEqual(0.61)
    expect(t[t.length - 1]).toBeGreaterThanOrEqual(0.79)
    expect(t).toEqual([0.6, 0.65, 0.7, 0.75, 0.8])
  })
  it('pads a domain around the data', () => {
    const { domain } = domainFor([0.5, 0.75])
    expect(domain[0]).toBeLessThan(0.5)
    expect(domain[1]).toBeGreaterThan(0.75)
  })
  it('makes a symmetric domain for differences', () => {
    const { domain, ticks } = symmetricDomain([-0.13, 0.02])
    expect(domain[0]).toBe(-domain[1])
    expect(domain[1]).toBeGreaterThanOrEqual(0.13)
    expect(ticks).toContain(0)
  })
})
