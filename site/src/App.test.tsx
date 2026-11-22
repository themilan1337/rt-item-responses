// Every number a reader sees on the page is in results/summary.json (formatted as the page formats
// it), apart from a short list of structural numbers (figure and note numbers, years, the paper's 8,192).
// The page is rendered to HTML on the server; charts and formulas are graphics (their values are in the Table tab,
// which is rendered too), so <svg>, KaTeX, code and links are left out before reading numbers.
import { renderToString } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { fmt, fmtDiff, int, share } from './lib/format'
import { summary } from './lib/results'

// Structural: the paper's context, the canary threshold, 0.5 for accuracy, the 95% level, years in citations,
// the 12-core machine, Python 3.12 and package 1.11.0.
const STRUCTURAL = new Set(['8,192', '0.99', '0.5', '95%', '1960', '1968', '1993', '2000', '2025', '2026', '12', '3.12', '1.11'])

function allowed(): Set<string> {
  const out = new Set<string>(STRUCTURAL)
  const add = (v: unknown) => {
    if (typeof v === 'string') {
      // numbers inside generated sentences, dates and licence names are in summary.json as text
      for (const n of v.match(/\d[\d,]*(\.\d+)?%?/g) ?? []) out.add(n.replace(/,$/, ''))
      return
    }
    if (typeof v !== 'number') return
    if (v < 0) add(-v)
    for (const m of ['auc', 'logloss', 'accuracy'] as const) {
      out.add(fmt(v, m).replace('−', '-'))
      out.add(fmtDiff(v, m).replace('−', '-').replace('+', '').replace(' pt', ''))
    }
    out.add(int(v))
    out.add(String(v))
    out.add(share(v))
    out.add(`${Math.round(v * 100)}%`)
    out.add(`${Math.round((1 - v) * 100)}%`)
    out.add(v.toPrecision(2))
  }
  const walk = (x: unknown) => {
    if (Array.isArray(x)) x.forEach(walk)
    else if (x && typeof x === 'object') Object.values(x).forEach(walk)
    else add(x)
  }
  walk(summary)
  for (const t of summary.tables) add(t.pool + summary.split.held_out_per_person)
  for (const t of summary.tables) out.add(String(t.pool))
  for (let i = 0; i <= 20; i++) out.add(String(i)) // figure, table and note numbers, k on axes, counts of sections
  return out
}

function visibleNumbers(html: string): string[] {
  const text = html
    .replace(/<svg[\s\S]*?<\/svg>/g, ' ')
    .replace(/<span class="kit-math[\s\S]*?<\/math><\/span>[\s\S]*?<\/span><\/span><\/span>/g, ' ')
    .replace(/<code[\s\S]*?<\/code>/g, ' ')
    .replace(/<a [\s\S]*?<\/a>/g, ' ')
    .replace(/<pre[\s\S]*?<\/pre>/g, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&#x27;|&quot;|&amp;/g, ' ')
  return (text.match(/\d[\d,]*(\.\d+)?%?/g) ?? []).map((n) => n.replace(/,$/, ''))
}

// The theme toggle reads the theme attribute set before paint; a two-line stand-in is enough on the server.
globalThis.document ??= { documentElement: { getAttribute: () => 'light' } } as unknown as Document
const { default: App } = await import('./App')

describe('page numbers', () => {
  const html = renderToString(<App />)
  it('renders the result sentence and every table', () => {
    expect(html).toContain(summary.sentences.result.replace(/'/g, '&#x27;'))
    for (const t of summary.tables) expect(html).toContain(t.name)
  })
  it('shows no number that is not in summary.json', () => {
    const ok = allowed()
    const stray = [...new Set(visibleNumbers(html))].filter((n) => !ok.has(n))
    expect(stray).toEqual([])
  })
})
