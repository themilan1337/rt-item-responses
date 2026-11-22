import { describe, expect, it } from 'vitest'
import { fmt, fmtDiff, fmtInterval, int, longDate, share, xPos } from './format'

describe('format', () => {
  it('formats metrics', () => {
    expect(fmt(0.74219, 'auc')).toBe('0.742')
    expect(fmt(0.5, 'logloss')).toBe('0.500')
    expect(fmt(0.7421, 'accuracy')).toBe('74.2%')
  })
  it('signs differences with a true minus', () => {
    expect(fmtDiff(-0.0341, 'auc')).toBe('−0.034')
    expect(fmtDiff(0.012, 'auc')).toBe('+0.012')
    expect(fmtDiff(-0.0001, 'auc')).toBe('0.000')
    expect(fmtDiff(0.021, 'accuracy')).toBe('+2.1 pt')
  })
  it('writes intervals in brackets', () => {
    expect(fmtInterval(0.731, 0.7534, 'auc')).toBe('[0.731, 0.753]')
    expect(fmtInterval(-0.05, 0.01, 'auc', true)).toBe('[−0.050, +0.010]')
  })
  it('formats counts, shares, dates and the log axis', () => {
    expect(int(386760)).toBe('386,760')
    expect(share(0.5671)).toBe('56.7%')
    expect(longDate('2026-11-23')).toBe('23 November 2026')
    expect(xPos(0)).toBe(0)
    expect(xPos(63)).toBe(6)
  })
})
